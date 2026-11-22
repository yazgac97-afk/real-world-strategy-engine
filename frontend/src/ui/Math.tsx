import katex from "katex";
import "katex/dist/katex.min.css";

/** LaTeX formula (KaTeX, bundled — works offline). */
export function Tex({ src, block = false }: { src: string; block?: boolean }) {
  let html = "";
  try { html = katex.renderToString(src, { throwOnError: false, displayMode: block }); } catch { html = src; }
  return <span className={block ? "tex block" : "tex"} dangerouslySetInnerHTML={{ __html: html }} />;
}

/** Text with clickable [P123] passage references. */
export function RefText({ text, onRef }: { text: string; onRef: (id: number) => void }) {
  return (
    <>{(text || "").split(/(\[P\d+\])/g).map((part, i) => {
      const m = part.match(/\[P(\d+)\]/);
      return m ? <a key={i} href="#" className="mono" style={{ color: "var(--gold)", fontSize: "0.9em" }} onClick={(e) => { e.preventDefault(); onRef(+m[1]); }}>{part}</a> : <span key={i}>{part}</span>;
    })}</>
  );
}
