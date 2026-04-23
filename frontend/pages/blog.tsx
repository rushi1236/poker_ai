// frontend/pages/blog.tsx
import fs from "fs";
import path from "path";
import React from "react";
import Head from "next/head";
import Link from "next/link";

type Post = { slug: string; title: string };

export async function getStaticProps() {
  try {
    const blogDir = path.join(process.cwd(), "content", "blog");
    const filenames = fs.existsSync(blogDir) ? fs.readdirSync(blogDir) : [];
    const posts: Post[] = filenames
      .filter((f) => f.endsWith(".md") || f.endsWith(".mdx") || f.endsWith(".mdown"))
      .map((fn) => {
        const slug = fn.replace(/\.(md|mdx|mdown)$/, "");
        const raw = fs.readFileSync(path.join(blogDir, fn), "utf8");
        const firstLine = raw.split("\n").find(Boolean) || "";
        const titleMatch = firstLine.match(/^#\s+(.*)/);
        return { slug, title: titleMatch ? titleMatch[1] : slug };
      });

    return { props: { posts } };
  } catch (err) {
    console.error("error reading blog posts:", err);
    return { props: { posts: [] } };
  }
}

export default function BlogPage({ posts }: { posts: Post[] }) {
  return (
    <>
      <Head>
        <title>Learn Poker — Blog</title>
      </Head>
      <main className="p-6">
        <h1 className="text-2xl font-bold mb-4">Blog</h1>
        {posts.length === 0 ? (
          <p>No posts found.</p>
        ) : (
          <ul className="list-disc pl-6">
            {posts.map((p) => (
              <li key={p.slug}>
                <Link href={`/blog/${p.slug}`}>{p.title}</Link>
              </li>
            ))}
          </ul>
        )}
      </main>
    </>
  );
}
