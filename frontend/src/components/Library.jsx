import { useState, useCallback } from "react";
import { Search, FileText, Loader2, Inbox, BookOpen, Wand2, Hash } from "lucide-react";
import { searchDocuments } from "../api";

export default function Library() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = useCallback(async (e) => {
    e?.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    try {
      const data = await searchDocuments({ query: trimmed, top_k: 8 });
      setResults(data);
    } catch (err) {
      setError(err.message || "حدث خطأ أثناء البحث");
      setResults(null);
    } finally {
      setLoading(false);
    }
  }, [query]);

  return (
    <div className="h-full flex flex-col overflow-hidden bg-white">
      {/* Top Header Area */}
      <header className="border-b border-border bg-card px-8 py-5 text-start flex-shrink-0">
        <p className="text-xs font-semibold text-slate-400 tracking-wider uppercase">
          المكتبة البحثية
        </p>
        <h1 className="mt-2 text-2xl font-bold text-slate-950">البحث الدلالي في الوثائق</h1>
        <p className="mt-2 text-sm text-slate-500 leading-relaxed max-w-2xl">
          استرجع المقاطع ذات الصلة من الأرشيف القانوني والتنظيمي الانتخابي عبر بحث دلالي دقيق.
        </p>
      </header>

      {/* Search Bar Form */}
      <div className="flex-shrink-0 bg-white border-b border-border">
        <div className="max-w-4xl mx-auto px-6 py-5">
          <form onSubmit={handleSearch} className="relative">
            <div className="flex items-stretch rounded-md border border-border bg-white shadow-sm focus-within:border-[#1a429b] focus-within:ring-1 focus-within:ring-[#1a429b]/20 transition text-start">
              <div className="flex items-center pr-4 pl-3 text-slate-400">
                <Search className="h-5 w-5" />
              </div>
              <input
                id="search-input"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="أدخل استعلام البحث (مثال: شروط الترشّح للانتخابات التشريعية)"
                className="flex-1 bg-transparent py-3.5 text-sm text-slate-800 placeholder:text-slate-400 outline-none"
              />
              <button
                id="search-button"
                type="submit"
                disabled={loading || !query.trim()}
                className="m-1.5 inline-flex items-center gap-2 rounded-md bg-[#1a429b] px-5 text-sm font-medium text-white hover:bg-[#15357a] disabled:opacity-50 disabled:cursor-not-allowed transition cursor-pointer"
              >
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                بحث
              </button>
            </div>
          </form>
          {results && (
            <p className="mt-3 text-[13px] text-slate-500 text-start">
              تم العثور على <span className="font-bold text-[#1a429b]">{results.total_results}</span> نتيجة
              {results.query && <span> عن «<span className="text-slate-700">{results.query}</span>»</span>}
            </p>
          )}
        </div>
      </div>

      {/* Results Area */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-6 py-8 space-y-6">
          {loading && <SkeletonList />}

          {!loading && error && (
            <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600 text-start">
              {error}
            </div>
          )}

          {!loading && results && results.total_results === 0 && !error && (
            <EmptyState
              title="لا توجد نتائج"
              description="لم يتم العثور على وثائق مطابقة لاستعلامك. حاول تحسين الكلمات المفتاحية."
            />
          )}

          {!loading && !results && !error && (
            <EmptyState
              title="ابدأ البحث في الأرشيف"
              description="ستظهر هنا المقاطع المسترجعة من المصادر الرسمية مع الإشارة إلى الوثيقة ورقم الصفحة."
            />
          )}

          {!loading && results && results.total_results > 0 && (
            <>
              <div className="flex items-baseline justify-between mb-4 text-start">
                <h2 className="text-sm font-semibold text-slate-800">
                  نتائج البحث ({results.results.length})
                </h2>
                <span className="text-xs text-slate-400">مرتبة حسب الصلة</span>
              </div>
              <ul className="space-y-4">
                {results.results.map((r, i) => (
                  <ResultCard key={r.chunk_id || i} chunk={r} index={i + 1} />
                ))}
              </ul>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function normalizeText(text) {
  if (!text) return "";
  return text
    .replace(/\r\n/g, "\n")
    .split(/\n{2,}/)
    .map(para => para.replace(/\s*\n\s*/g, " ").replace(/\s+/g, " ").trim())
    .join("\n\n");
}

function ResultCard({ chunk, index }) {
  const [displayText, setDisplayText] = useState(normalizeText(chunk.snippet));
  const [isRestored, setIsRestored] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleRestoreText = async () => {
    if (isLoading || isRestored) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch("/api/v1/restore-text", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          text: chunk.snippet,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `API error: ${response.status}`);
      }

      const data = await response.json();
      setDisplayText(normalizeText(data.restored_text));
      setIsRestored(true);
      console.log(`Text restoration successful using model: ${data.model_used}`);
    } catch (err) {
      const errorMessage = err.message || "خطأ في استعادة النص. حاول مرة أخرى.";
      setError(errorMessage);
      console.error("Text restoration error:", err);
    } finally {
      setIsLoading(false);
    }
  };

  const score = chunk.score;
  const source = chunk.source_file || "";
  const page = chunk.page_number;

  return (
    <li className="rounded-lg border border-border bg-card shadow-sm hover:border-[#1a429b]/40 hover:shadow transition flex flex-col text-start overflow-hidden">
      {/* Header: File details, Page and Badge */}
      <div className="px-5 py-3 border-b border-border bg-slate-50/50 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="shrink-0 flex h-7 w-7 items-center justify-center rounded bg-[#1a429b]/5 text-[#1a429b] text-xs font-bold">
            {String(index).padStart(2, "0")}
          </div>
          <div className="flex items-center gap-3 text-xs text-slate-500 truncate">
            <span className="flex items-center gap-1.5 shrink-0">
              <FileText className="w-3.5 h-3.5 text-slate-400" />
              <span className="font-semibold text-slate-700 truncate" title={source}>
                {source.replace(/\.[^.]+$/, "")}
              </span>
            </span>
            {typeof page === "number" && (
              <span className="shrink-0 flex items-center gap-1">
                <Hash className="w-3.5 h-3.5 text-slate-400" />
                صفحة <span className="font-semibold text-slate-700">{page}</span>
              </span>
            )}
            {chunk.section && (
              <span className="hidden sm:inline text-slate-400 truncate max-w-[150px]">
                {chunk.section}
              </span>
            )}
          </div>
        </div>

        {/* Right Status Badge */}
        <div>
          {isRestored ? (
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-100 whitespace-nowrap">
              ✓ تم تصحيح النص
            </span>
          ) : (
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200 whitespace-nowrap">
              نص أولي
            </span>
          )}
        </div>
      </div>

      {/* Snippet preview */}
      <div className="p-5 flex-1">
        <p dir="auto" className="text-[14px] leading-8 text-slate-800 whitespace-pre-line text-start font-normal">
          {displayText}
        </p>

        {error && (
          <div className="text-[12px] text-red-600 p-2 bg-red-50 rounded border border-red-200 mt-3 text-start">
            {error}
          </div>
        )}
      </div>

      {/* Footer info & Correction triggers */}
      <div className="px-5 pb-4 pt-3 border-t border-border/40 bg-slate-50/20 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="flex items-center gap-4 text-xs text-slate-400">
          {chunk.language && (
            <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 uppercase tracking-wide font-medium">
              {chunk.language}
            </span>
          )}
        </div>

        <button
          onClick={handleRestoreText}
          disabled={isLoading || isRestored}
          className={`h-8 px-4 rounded-md text-xs font-semibold flex items-center justify-center gap-2 transition-all ${
            isRestored
              ? "bg-slate-100 text-slate-400 cursor-not-allowed border border-slate-200"
              : isLoading
                ? "bg-slate-200 text-slate-600 cursor-wait border border-slate-300 animate-pulse"
                : "bg-white text-slate-700 border border-slate-200 hover:bg-slate-50 hover:border-slate-300 hover:text-slate-900 active:bg-slate-100 cursor-pointer shadow-sm"
          }`}
        >
          {isLoading ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>جاري التصحيح...</span>
            </>
          ) : isRestored ? (
            <>
              <span>✓</span>
              <span>تم التصحيح</span>
            </>
          ) : (
            <>
              <Wand2 className="w-3.5 h-3.5 text-[#1a429b]" />
              <span>استعادة وتحسين النص بالذكاء الاصطناعي</span>
            </>
          )}
        </button>
      </div>
    </li>
  );
}

function SkeletonList() {
  return (
    <ul className="space-y-4">
      {Array.from({ length: 3 }).map((_, i) => (
        <li key={i} className="rounded-md border border-border bg-card p-5">
          <div className="flex gap-4">
            <div className="h-9 w-9 rounded-md bg-slate-100 animate-pulse" />
            <div className="flex-1 space-y-2 text-start">
              <div className="h-3 w-full bg-slate-100 rounded animate-pulse" />
              <div className="h-3 w-11/12 bg-slate-100 rounded animate-pulse" />
              <div className="h-3 w-2/3 bg-slate-100 rounded animate-pulse" />
              <div className="h-3 w-1/3 bg-slate-100 rounded animate-pulse mt-4" />
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}

function EmptyState({ title, description }) {
  return (
    <div className="rounded-md border border-dashed border-border bg-card/50 p-10 text-center flex flex-col items-center justify-center">
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-slate-100 text-slate-400">
        <Inbox className="h-5 w-5" />
      </div>
      <h3 className="mt-4 text-sm font-semibold text-slate-800">{title}</h3>
      <p className="mt-1 text-sm text-slate-500 max-w-md mx-auto">{description}</p>
    </div>
  );
}
