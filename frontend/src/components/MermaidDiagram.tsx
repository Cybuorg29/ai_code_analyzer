"use client";

import React, { useEffect, useId, useState } from "react";
import { Copy, Check, Code2 } from "lucide-react";

interface Props {
  chart: string;
  title?: string;
}

export default function MermaidDiagram({ chart, title }: Props) {
  const id = useId().replace(/:/g, "_");
  const [svg, setSvg] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [showRaw, setShowRaw] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    async function render() {
      if (!chart?.trim()) return;
      try {
        const mermaid = (await import("mermaid")).default;
        mermaid.initialize({
          startOnLoad: false,
          theme: "dark",
          securityLevel: "loose",
          themeVariables: {
            primaryColor: "#1e293b",
            primaryTextColor: "#f1f5f9",
            primaryBorderColor: "#6366f1",
            lineColor: "#64748b",
            secondaryColor: "#0f172a",
            tertiaryColor: "#1e293b",
            fontFamily: "Inter, system-ui, sans-serif",
          },
        });
        const renderId = `mmd_${id}_${Date.now()}`;
        const { svg: rendered } = await mermaid.render(renderId, chart);
        if (active) {
          setSvg(rendered);
          setError("");
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Unable to render Mermaid diagram");
        }
      }
    }
    render();
    return () => {
      active = false;
    };
  }, [chart, id]);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(chart);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-[#0d1322] overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-800/80 bg-slate-900/60">
        <span className="text-xs font-medium text-slate-300">{title || "Diagram"}</span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowRaw((v) => !v)}
            className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            <Code2 className="w-3.5 h-3.5" />
            {showRaw ? "Rendered" : "Mermaid Source"}
          </button>
          <button
            onClick={handleCopy}
            className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? "Copied" : "Copy"}
          </button>
        </div>
      </div>

      {showRaw || error ? (
        <div className="p-4">
          {error && (
            <p className="text-xs text-amber-400 mb-2">
              Showing Mermaid source (preview fallback: {error})
            </p>
          )}
          <pre className="text-xs font-mono text-slate-300 overflow-x-auto whitespace-pre-wrap">{chart}</pre>
        </div>
      ) : (
        <div
          className="p-4 overflow-x-auto flex justify-center min-h-[140px] [&_svg]:max-w-full [&_svg]:h-auto"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      )}
    </div>
  );
}
