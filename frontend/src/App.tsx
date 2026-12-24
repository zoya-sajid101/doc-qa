import { FormEvent, useEffect, useRef, useState } from 'react'

const ASK_URL = 'http://127.0.0.1:8000/ask'

type Source = {
  file: string
  page: string | number
}

type AskResponse = {
  answer: string
  sources: Source[]
}

type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: Source[]
}

function sourceLabel(source: Source): string {
  const fileName = source.file.split(/[/\\]/).pop() ?? source.file
  return `${fileName} · page ${source.page}`
}

export default function App() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    listRef.current?.scrollTo({
      top: listRef.current.scrollHeight,
      behavior: 'smooth',
    })
  }, [messages, loading])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || loading) return

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: trimmed,
    }

    setMessages((prev) => [...prev, userMessage])
    setQuestion('')
    setError(null)
    setLoading(true)

    try {
      const response = await fetch(ASK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: trimmed }),
      })

      if (!response.ok) {
        throw new Error(`Request failed with status ${response.status}`)
      }

      const data = (await response.json()) as AskResponse
      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: data.answer,
        sources: data.sources ?? [],
      }
      setMessages((prev) => [...prev, assistantMessage])
    } catch (err) {
      const message =
        err instanceof Error ? err.message : 'Something went wrong while asking.'
      setError(message)
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  return (
    <div className="flex h-full flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white px-4 py-4 shadow-sm">
        <div className="mx-auto flex w-full max-w-3xl items-center justify-between">
          <div>
            <h1 className="text-lg font-semibold tracking-tight">Doc QA</h1>
            <p className="text-sm text-slate-500">
              Ask questions about your ingested documents
            </p>
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col overflow-hidden px-4 py-4">
        <div
          ref={listRef}
          className="flex-1 space-y-4 overflow-y-auto rounded-2xl border border-slate-200 bg-white p-4"
        >
          {messages.length === 0 && !loading ? (
            <div className="flex h-full items-center justify-center text-center text-sm text-slate-500">
              Type a question below to start chatting with your documents.
            </div>
          ) : (
            messages.map((message) => (
              <article
                key={message.id}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] ${message.role === 'user' ? 'items-end' : 'items-start'} flex flex-col gap-2`}
                >
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm leading-6 whitespace-pre-wrap ${
                      message.role === 'user'
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-800'
                    }`}
                  >
                    {message.content}
                  </div>
                  {message.role === 'assistant' &&
                    message.sources &&
                    message.sources.length > 0 && (
                      <div className="w-full rounded-lg bg-gray-100 px-3 py-2 text-xs text-gray-600">
                        <p className="mb-1 font-medium text-gray-500">Sources</p>
                        <ul className="space-y-0.5">
                          {message.sources.map((source, index) => (
                            <li key={`${source.file}-${source.page}-${index}`}>
                              {sourceLabel(source)}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                </div>
              </article>
            ))
          )}

          {loading && (
            <div className="flex justify-start">
              <div className="flex items-center gap-2 rounded-2xl bg-slate-100 px-4 py-3 text-sm text-slate-600">
                <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400" />
                <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400 [animation-delay:150ms]" />
                <span className="h-2 w-2 animate-pulse rounded-full bg-slate-400 [animation-delay:300ms]" />
                <span>Thinking…</span>
              </div>
            </div>
          )}
        </div>

        {error && (
          <p className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </p>
        )}

        <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about the documents…"
            disabled={loading}
            className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none ring-slate-400 placeholder:text-slate-400 focus:ring-2 disabled:bg-slate-100"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="rounded-xl bg-slate-900 px-5 py-3 text-sm font-medium text-white disabled:cursor-not-allowed disabled:bg-slate-400"
          >
            {loading ? 'Sending…' : 'Send'}
          </button>
        </form>
      </main>
    </div>
  )
}
