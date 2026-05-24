import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Send, Loader2, User, Landmark, FileText, BookOpen, AlertCircle } from "lucide-react";
import { chatWithAssistant } from "../api";

export default function ChatAssistant({ onSend }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const scrollerRef = useRef(null);

  useEffect(() => {
    scrollerRef.current?.scrollTo({ top: scrollerRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  async function handleSubmit(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    const userMsg = { role: "user", content: text };
    const next = [...messages, userMsg];
    setMessages(next);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      let res;
      if (onSend) {
        res = await onSend({ message: text, history: messages });
      } else {
        const historyData = messages.map((m) => ({
          role: m.role,
          content: m.content,
        }));
        const data = await chatWithAssistant({
          query: text,
          top_k: 7,
          history: historyData,
        });
        res = {
          content: data.answer,
          citations: data.citations || [],
          grounded: data.grounded,
        };
      }
      
      setMessages((prev) => [
        ...prev,
        { 
          role: "assistant", 
          content: res.content, 
          citations: res.citations,
          grounded: res.grounded
        },
      ]);
    } catch (err) {
      setError(err.message || "تعذّر الحصول على الإجابة من النظام. يرجى المحاولة مرة أخرى.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col h-full bg-white">
      <header className="border-b border-border bg-card px-8 py-5 text-start">
        <p className="text-xs font-semibold text-slate-400 tracking-wider uppercase">
          المساعد المعرفي الذكي
        </p>
        <h1 className="mt-1 text-xl font-bold text-slate-900">الاستشارة الانتخابية المؤسسية</h1>
        <p className="mt-1 text-xs text-slate-500">
          إجابات مستندة إلى الأرشيف الرسمي مع توثيق المصادر.
        </p>
      </header>

      <div ref={scrollerRef} className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-4xl px-6 py-8 space-y-6">
          {messages.length === 0 && <ChatEmpty />}

          {messages.map((m, i) => (
            <MessageBubble key={i} message={m} />
          ))}

          {loading && (
            <div className="flex gap-4 text-start">
              <Avatar role="assistant" />
              <div className="flex items-center gap-2 text-sm text-slate-500 pt-2">
                <Loader2 className="h-4 w-4 animate-spin text-[#1a429b]" />
                جاري استرجاع المعلومات من الأرشيف…
              </div>
            </div>
          )}

          {error && (
            <div className="flex items-start gap-3 p-4 rounded-lg bg-red-50 border border-red-200 text-start">
              <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-[14px] font-semibold text-red-800">خطأ</p>
                <p className="text-[13px] text-red-600 mt-0.5">{error}</p>
              </div>
            </div>
          )}
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        className="border-t border-border bg-card px-6 py-4"
      >
        <div className="mx-auto max-w-4xl">
          <div className="flex items-end gap-2 rounded-md border border-border bg-background focus-within:border-primary focus-within:ring-1 focus-within:ring-primary transition">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
              rows={1}
              placeholder="اطرح سؤالك حول النظام الانتخابي…"
              className="flex-1 resize-none bg-transparent px-4 py-3 text-sm text-slate-800 placeholder:text-slate-400 outline-none max-h-40 text-start"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="m-1.5 inline-flex items-center gap-2 rounded-md bg-[#1a429b] px-4 py-2 text-sm font-medium text-white hover:bg-[#15357a] disabled:opacity-50 disabled:cursor-not-allowed transition shrink-0 cursor-pointer"
            >
              <Send className="h-4 w-4" />
              إرسال
            </button>
          </div>
          <p className="mt-2 text-[11px] text-slate-400 text-center">
            تستند الإجابات إلى الوثائق الرسمية المُفهرسة. تحقّق دائماً من المصدر المُستشهد به.
          </p>
        </div>
      </form>
    </div>
  );
}

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  return (
    <div className="flex gap-4 text-start">
      <Avatar role={message.role} />
      <div className="flex-1 min-w-0">
        <div className="text-xs font-semibold text-slate-400 mb-1">
          {isUser ? "المستخدم" : "المساعد المؤسسي"}
        </div>
        {isUser ? (
          <p className="text-[15px] leading-8 text-slate-800 whitespace-pre-wrap">
            {message.content}
          </p>
        ) : (
          <div className="prose-rtl text-[15px] text-slate-800">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>
        )}

        {!isUser && message.citations && message.citations.length > 0 && (
          <CitationsBlock citations={message.citations} />
        )}
        
        {!isUser && message.grounded === false && (
          <div className="mt-3 flex items-center gap-2 text-[12px] text-amber-600 bg-amber-50 border border-amber-200 px-3 py-1.5 rounded">
            <AlertCircle className="w-3.5 h-3.5" />
            هذه الإجابة قد لا تكون مدعومة بالكامل بالوثائق المتاحة
          </div>
        )}
      </div>
    </div>
  );
}

function CitationsBlock({ citations }) {
  return (
    <div className="mt-5 rounded-md border border-border bg-card">
      <div className="flex items-center gap-2 border-b border-border px-4 py-2.5">
        <BookOpen className="h-4 w-4 text-[#1a429b]" />
        <h4 className="text-xs font-semibold text-slate-800">المصادر المُستشهد بها</h4>
        <span className="text-[11px] text-slate-400 ms-auto">{citations.length} مرجع</span>
      </div>
      <ol className="divide-y divide-border">
        {citations.map((c, i) => {
          const source = c.source || c.source_file || "";
          const page = typeof c.page === "number" ? c.page : c.page_number;
          return (
            <li key={i} className="flex items-center gap-3 px-4 py-2.5 text-sm">
              <span className="font-mono text-[11px] text-slate-400 w-6">[{i + 1}]</span>
              <FileText className="h-3.5 w-3.5 text-slate-400 shrink-0" />
              <span className="text-slate-800 font-medium truncate" title={source}>
                {source.replace(/\.[^.]+$/, "")}
              </span>
              {typeof page === "number" && (
                <span className="ms-auto text-xs text-slate-400">
                  صفحة <span className="font-medium text-slate-800">{page}</span>
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Avatar({ role }) {
  const isUser = role === "user";
  return (
    <div
      className={[
        "shrink-0 h-9 w-9 rounded-md flex items-center justify-center border",
        isUser
          ? "bg-card border-border text-slate-600"
          : "bg-[#1a429b] border-[#1a429b] text-white",
      ].join(" ")}
    >
      {isUser ? <User className="h-4 w-4" /> : <Landmark className="h-4 w-4" />}
    </div>
  );
}

function ChatEmpty() {
  return (
    <div className="rounded-md border border-dashed border-border bg-card/50 p-8">
      <div className="flex items-center gap-3">
        <div className="h-10 w-10 rounded-md bg-[#1a429b]/10 text-[#1a429b] flex items-center justify-center shrink-0">
          <Landmark className="h-5 w-5" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-slate-800 text-right">مرحباً بك في المساعد المؤسسي</h3>
          <p className="text-xs text-slate-500 mt-0.5 text-right">
            اطرح سؤالاً حول التشريعات والإجراءات الانتخابية للحصول على إجابة موثّقة.
          </p>
        </div>
      </div>
    </div>
  );
}