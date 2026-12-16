import { notFound } from "next/navigation";
import Link from "next/link";
import { posts } from "../../../lib/content/posts";
import { evidenceUrl } from "../../../lib/content/public-pages";
import { StructuredData } from "../../../components/marketing/StructuredData";
import { Site } from "../../../components/marketing/Site";
import { Share } from "../../../components/marketing/Articles";
import { publicMetadata } from "../../../components/marketing/metadata";
export function generateStaticParams() {
  return posts.map(({ slug }) => ({ slug }));
}
type Props = { params: Promise<{ slug: string }> };
async function article({ params }: Props) {
  const { slug } = await params;
  return posts.find((p) => p.slug === slug) ?? notFound();
}
export async function generateMetadata(props: Props) {
  return publicMetadata((await article(props)).path);
}
export default async function Page(props: Props) {
  const post = await article(props);
  return (
    <Site path={post.path}>
      <StructuredData post={post} />
      <article className="w-full max-w-4xl mx-auto py-12 px-4 sm:px-6 space-y-8">
        <Link className="inline-flex items-center underline" href="/blog">
          Back to blog
        </Link>
        <div className="space-y-4">
          <span className="text-xs">{post.category}</span>
          <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight">
            {post.title}
          </h1>
          <p className="text-sm italic">{post.lead.text}</p>
          <div className="flex justify-between items-center">
            <span className="text-xs">Relaymark engineering notes</span>
            <Share />
          </div>
        </div>
        {post.paragraphs.map((p) => (
          <p className="text-sm leading-relaxed" key={p}>
            {p}
          </p>
        ))}
        <div className="flex gap-4 flex-wrap text-sm">
          {[
            post.lead.evidence,
            "docs/design-" + post.source + "-verification.md",
          ].map((file, i) => (
            <a
              className="underline inline-flex items-center"
              key={file}
              href={evidenceUrl(file)}
            >
              {i ? "Verification notes" : "Design decision"}
            </a>
          ))}
        </div>
        <Link className="inline-flex items-center underline" href="/blog">
          All posts
        </Link>
      </article>
    </Site>
  );
}
