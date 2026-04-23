// frontend/pages/blog/[slug].tsx
import fs from "fs";
import path from "path";
import React from "react";
import Head from "next/head";
import { GetStaticPaths, GetStaticProps } from "next";
import { MDXRemote, MDXRemoteSerializeResult } from "next-mdx-remote";
import { serialize } from "next-mdx-remote/serialize";

type Props = {
  slug: string;
  source: MDXRemoteSerializeResult | null;
  raw?: string;
};

export const getStaticPaths: GetStaticPaths = async () => {
  const blogDir = path.join(process.cwd(), "content", "blog");
  const filenames = fs.existsSync(blogDir) ? fs.readdirSync(blogDir) : [];
  const paths = filenames
    .filter((f) => f.endsWith(".md") || f.endsWith(".mdx") || f.endsWith(".mdown"))
    .map((fn) => ({ params: { slug: fn.replace(/\.(md|mdx|mdown)$/, "") } }));
  return { paths, fallback: false };
};

export const getStaticProps: GetStaticProps<Props> = async ({ params }) => {
  try {
    const slug = String(params?.slug || "");
    const file = path.join(process.cwd(), "content", "blog", `${slug}.mdx`);
    let content = "";
    if (fs.existsSync(file)) {
      content = fs.readFileSync(file, "utf8");
    } else {
      // try .md
      const alt = path.join(process.cwd(), "content", "blog", `${slug}.md`);
      if (fs.existsSync(alt)) {
        content = fs.readFileSync(alt, "utf8");
      }
    }

    if (!content) {
      return { notFound: true };
    }

    // serialize with next-mdx-remote
    const mdxSource = await serialize(content, { mdxOptions: { remarkPlugins: [], rehypePlugins: [] } });

    return {
      props: {
        slug,
        source: mdxSource,
      },
    };
  } catch (err) {
    console.error("Error loading blog post", err);
    return { notFound: true };
  }
};

export default function PostPage({ slug, source, raw }: Props) {
  return (
    <>
      <Head>
        <title>Post: {slug}</title>
      </Head>
      <div className="min-h-screen bg-[#071012] text-gray-100 p-6">
        <h1 className="text-3xl font-bold mb-6">Post: {slug}</h1>
        {source ? <MDXRemote {...source} /> : <pre>{raw ?? "No content"}</pre>}
      </div>
    </>
  );
}
