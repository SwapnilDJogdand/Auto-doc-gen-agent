"use client";

import { useState } from "react";

export default function Home() {
  const [request, setRequest] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<null | {
    message: string;
    doc_type: string;
    assumptions: string[];
    task_plan: string[];
    reflection_notes?: string | null;
    download_url?: string;
  }>(null);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch("http://127.0.0.1:8000/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Failed to generate document");
      }

      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 px-6 py-16 text-slate-100">
      <div className="mx-auto flex max-w-4xl flex-col gap-8 rounded-2xl border border-slate-800 bg-slate-900/80 p-8 shadow-2xl shadow-black/30">
        <div className="space-y-3">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-cyan-400">
            Autonomous Document Agent
          </p>
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
            Generate polished documents from plain English.
          </h1>
          <p className="max-w-2xl text-lg text-slate-400">
            Describe the kind of document you want, and the agent will plan it,
            draft it, reflect on it, and produce a Word file for you.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <textarea
            value={request}
            onChange={(e) => setRequest(e.target.value)}
            placeholder="Example: Create meeting minutes for a product sync between engineering and design teams"
            className="min-h-36 w-full rounded-xl border border-slate-700 bg-slate-800 px-4 py-3 text-base outline-none placeholder:text-slate-500 focus:border-cyan-500"
          />
          <button
            type="submit"
            disabled={loading || !request.trim()}
            className="rounded-xl bg-cyan-500 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
          >
            {loading ? "Generating..." : "Generate Document"}
          </button>
        </form>

        {error ? (
          <div className="rounded-xl border border-red-700/40 bg-red-950/40 p-4 text-red-300">
            {error}
          </div>
        ) : null}

        {result ? (
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-5">
            <h2 className="text-xl font-semibold text-white">Result</h2>
            <p className="mt-2 text-slate-300">{result.message}</p>

            <div className="mt-4 flex flex-wrap gap-3 text-sm text-slate-400">
              <span className="rounded-full bg-slate-800 px-3 py-1">Type: {result.doc_type}</span>
              {result.download_url ? (
                <a
                  href={`http://127.0.0.1:8000${result.download_url}`}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-full bg-cyan-600 px-3 py-1 font-medium text-white hover:bg-cyan-500"
                >
                  Download .docx
                </a>
              ) : null}
            </div>

            <div className="mt-6 grid gap-6 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-400">
                  Assumptions
                </h3>
                {result.assumptions && result.assumptions.length > 0 ? (
                  <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-slate-300">
                    {result.assumptions.map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-sm text-slate-400">No assumptions were needed.</p>
                )}
              </div>

              <div>
                <h3 className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-400">
                  Plan
                </h3>
                <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm text-slate-300">
                  {result.task_plan.map((step, index) => (
                    <li key={index}>{step}</li>
                  ))}
                </ol>
              </div>
            </div>

            {result.reflection_notes ? (
              <div className="mt-6 rounded-lg border border-slate-800 bg-slate-900/80 p-4">
                <h3 className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-400">
                  Reflection Notes
                </h3>
                <p className="mt-2 text-sm text-slate-300">{result.reflection_notes}</p>
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    </main>
  );
}
