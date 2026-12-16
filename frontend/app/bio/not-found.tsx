import { BrandMark } from "../../components/Brand";
import Link from "next/link";
export default function NotFound() {
  return (
    <>
      <a className="skip-content" href="#main-content">Skip to content</a>
      <header className="p-4">
        <BrandMark />
      </header>
      <main id="main-content" data-relaymark-not-found className="p-6">
        <h1>Page not found</h1>
        <p>This page is unavailable.</p>
        <Link href="/" prefetch={false}>
          Home
        </Link>
      </main>
    </>
  );
}
