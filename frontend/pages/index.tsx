// frontend/pages/index.tsx
import Head from "next/head";
import Link from "next/link";
import React from "react";

export default function Home() {
  return (
    <>
      <Head>
        <title>PokerForge</title>
      </Head>
      <main className="flex min-h-screen items-center justify-center px-6 py-10">
        <section className="w-full max-w-3xl rounded-[2rem] border border-white/10 bg-white/[0.04] p-8 text-center shadow-2xl md:p-12">
          <p className="mb-3 text-sm font-semibold uppercase tracking-[0.35em] text-emerald-300">
            AI poker lab
          </p>
          <h1 className="text-5xl font-black tracking-tight text-white md:text-7xl">
            PokerForge
          </h1>
          <p className="mx-auto mt-4 max-w-xl text-slate-300">
            Play heads-up poker against trained bots, review the evaluation suite,
            or learn the strategy behind the decisions.
          </p>
        <div className="mt-8 flex flex-wrap justify-center gap-4">
          {/* Next 13 Link: just pass className or child element, don't wrap <a> */}
          <Link href="/play" className="rounded-xl bg-felt px-6 py-3 font-semibold shadow">
            Play Now
          </Link>
          <Link href="/eval" className="rounded-xl bg-yellow-500 px-6 py-3 font-semibold text-black shadow">
            View Evaluation
          </Link>
          <Link href="/blog" className="rounded-xl bg-gray-700/70 px-6 py-3 font-semibold">
            Learn Poker
          </Link>
        </div>
        </section>
      </main>
    </>
  );
}
