#!/usr/bin/env python3
"""Stream compressed PostgreSQL backups to age and restore locally.

Scheduled backups read BACKUP_DATABASE_URL and a public recipient file.
Remote dumps require the TLS session pooler. Operators may opt into loopback
dumps. Restore writes to RESTORE_DATABASE_URL only on loopback after
checking for existing user tables. No remote restore is supported.
"""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import parse_qs
from urllib.parse import unquote
from urllib.parse import urlsplit


def database_env(value: str, local: bool = False) -> dict[str, str]:
    """Validate the target before preparing a private libpq environment.

    Args:
        value: PostgreSQL connection string with a user and database.
        local: Restrict the host to loopback instead of the supported pooler.

    Returns:
        A copy of the environment with database connection fields. Do not log
        the result.

    Raises:
        ValueError: The scheme, host, port, TLS policy or required fields are
            invalid.
    """
    url = urlsplit(value)
    if url.scheme not in {"postgres", "postgresql"} or not url.hostname:
        raise ValueError("Invalid database connection configuration")
    if local:
        if url.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Local drill requires a loopback database")
    elif (
        url.port != 5432
        or not re.fullmatch(
            r"aws-[0-9]+-[a-z0-9-]+\.pooler\.supabase\.com", url.hostname
        )
        or parse_qs(url.query).get("sslmode")
        not in [["require"], ["verify-full"]]
    ):
        raise ValueError(
            "Backup requires the Supabase SESSION pooler on 5432 with TLS"
        )
    if not url.username or not url.path.strip("/"):
        raise ValueError("Database user and name required")
    return {
        **os.environ,
        "PGHOST": url.hostname,
        "PGPORT": str(url.port or 5432),
        "PGUSER": unquote(url.username),
        "PGPASSWORD": unquote(url.password or ""),
        "PGDATABASE": unquote(url.path.lstrip("/")),
        "PGCONNECT_TIMEOUT": "10",
        "PGSSLMODE": parse_qs(url.query).get(
            "sslmode", ["disable" if local else "require"]
        )[0],
    }


def create_backup(
    dsn: str, recipients: Path, output: Path, local: bool = False
) -> None:
    """Encrypt a read-only dump before publishing its output file.

    Stream the compressed archive through a pipe. Restrict the process file
    mask, verify the age header and size, then rename the partial file. This
    does not perform a restore drill.

    Args:
        dsn: Source database connection string.
        recipients: Text file of public age recipients.
        output: New encrypted archive path with an age suffix.
        local: Permit only loopback for a local drill.

    Raises:
        ValueError: The connection, recipients or output path failed
            validation.
        RuntimeError: A pipeline process failed or ciphertext checks failed.
        subprocess.TimeoutExpired: A child exceeded its wait budget.
        OSError: File or process setup failed.
    """
    env = database_env(dsn, local)
    keys = [
        line.strip()
        for line in recipients.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if not keys or any(
        not re.fullmatch(r"age1[0-9a-z]{58}", key) for key in keys
    ):
        raise ValueError("A valid public age recipient file is required")
    if output.suffix != ".age" or output.exists():
        raise ValueError("Choose a new .age output file")
    output.parent.mkdir(parents=True, exist_ok=True)
    os.umask(0o077)
    partial = output.with_suffix(".age.partial")
    dump = encrypt = None
    try:
        with tempfile.TemporaryFile() as errors, partial.open("xb") as target:
            dump = subprocess.Popen(
                [
                    "pg_dump",
                    "--format=custom",
                    "--compress=6",
                    "--no-owner",
                    "--no-acl",
                ],
                env=env,
                stdout=subprocess.PIPE,
                stderr=errors,
            )
            encrypt = subprocess.Popen(
                ["age", "--encrypt", "--recipients-file", str(recipients)],
                stdin=dump.stdout,
                stdout=target,
                stderr=errors,
            )
            assert dump.stdout is not None
            dump.stdout.close()
            encrypt_code = encrypt.wait(timeout=900)
            dump_code = dump.wait(timeout=30)
            if encrypt_code or dump_code:
                raise RuntimeError(
                    (
                        "Backup pipeline failed; inspect "
                        "connection/permissions/tool versions privately"
                    )
                )
        if partial.stat().st_size < 100 or not partial.open("rb").read(
            22
        ).startswith(b"age-encryption.org/v1"):
            raise RuntimeError("Encrypted output validation failed")
        partial.replace(output)
    finally:
        for process in (dump, encrypt):
            if process is not None and process.poll() is None:
                process.kill()
                process.wait()
        partial.unlink(missing_ok=True)


def restore_backup(dsn: str, identity: Path, source: Path) -> None:
    # Deliberately local-only: remote production restores require a
    # separate review.
    """Decrypt completely before restoring in a single transaction.

    Use a private temporary directory for plaintext. Reject non-loopback
    targets and targets containing user tables before executing the archive.

    Args:
        dsn: Local target connection string.
        identity: Path to the operator-held decryption identity.
        source: Encrypted archive to verify and restore.

    Raises:
        ValueError: The target fails connection or emptiness checks.
        subprocess.CalledProcessError: Decryption, catalog inspection or
            restore failed.
        subprocess.TimeoutExpired: A command exceeded its deadline.
        OSError: A file or required executable was unavailable.
    """
    env = database_env(dsn, local=True)
    os.umask(0o077)
    with (
        tempfile.TemporaryDirectory(prefix="relaymark-restore-") as folder,
        tempfile.TemporaryFile() as errors,
    ):
        plain = Path(folder) / "restore.dump"
        with plain.open("xb") as target:
            subprocess.run(
                ["age", "--decrypt", "--identity", str(identity), str(source)],
                stdout=target,
                stderr=errors,
                check=True,
                timeout=300,
            )
        # Authenticate the entire encrypted file before executing any SQL.
        empty = subprocess.run(
            [
                "psql",
                "-X",
                "-A",
                "-t",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                (
                    "SELECT count(*) FROM pg_class c JOIN "
                    "pg_namespace n ON n.oid=c.relnamespace WHERE "
                    "c.relkind IN ('r','p','f') AND n.nspname NOT IN "
                    "('pg_catalog','information_schema') AND "
                    "n.nspname NOT LIKE 'pg_toast%';"
                ),
            ],
            env=env,
            capture_output=True,
            check=True,
            timeout=30,
        )
        if empty.stdout.strip() != b"0":
            raise ValueError("Restore target must be an empty local database")
        subprocess.run(
            [
                "pg_restore",
                "--dbname",
                "",
                "--single-transaction",
                "--exit-on-error",
                "--no-owner",
                "--no-acl",
                str(plain),
            ],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=errors,
            check=True,
            timeout=900,
        )


def main() -> None:
    """Run the selected backup operation and print a bounded status.

    Return normally on success without exposing command details.

    Raises:
        SystemExit: Exit 1 on operational failure or 2 for invalid arguments.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["create", "restore"])
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument(
        "--recipients", type=Path, default=Path("backups/recipients.txt")
    )
    parser.add_argument("--identity", type=Path)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "create":
            create_backup(
                os.environ["BACKUP_DATABASE_URL"],
                args.recipients,
                args.file,
                args.local,
            )
        else:
            if not args.identity:
                raise ValueError("Identity file required")
            restore_backup(
                os.environ["RESTORE_DATABASE_URL"], args.identity, args.file
            )
        print("PASS: " + args.action + " completed")
    except Exception as exc:
        # Avoid printing database connection or encryption details.
        # subprocess exceptions may contain DSNs/SQL; print only class,
        # never details.
        print(
            "FAIL: backup/restore ("
            + type(exc).__name__
            + "); inspect configuration privately"
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
