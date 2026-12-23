
"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_BASE_URL = "https://agriadvisor-backend-dufx.onrender.com";

type Message = {
  role: "user" | "assistant";
  content: string;
};

type Conversation = {
  conversation_id: string;
  title: string;
  last_message: string;
  updated_at: string;
};

export default function Home() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);

  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");
  const [sidebarError, setSidebarError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const fetchConversations = useCallback(async () => {
    try {
      setSidebarError("");

      const response = await fetch(
        `${API_BASE_URL}/conversations`
      );

      if (!response.ok) {
        throw new Error("Unable to retrieve conversations.");
      }

      const data = await response.json();
      setConversations(data.conversations);
    } catch (err) {
      console.error("Conversation history error:", err);
      setSidebarError("Unable to load previous chats.");
    }
  }, []);

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  const startNewChat = () => {
    if (loading || loadingHistory) return;

    setMessages([]);
    setConversationId(null);
    setQuestion("");
    setError("");
    setSidebarOpen(true);
  };

  const openConversation = async (id: string) => {
    if (loading || loadingHistory) return;

    setLoadingHistory(true);
    setError("");
    setMessages([]);

    try {
      const response = await fetch(
        `${API_BASE_URL}/conversations/${id}/messages`
      );

      if (!response.ok) {
        throw new Error("Unable to load this conversation.");
      }

      const data = await response.json();

      setConversationId(data.conversation_id);
      setMessages(data.messages);
      setQuestion("");
      setSidebarOpen(true);
    } catch (err) {
      console.error("Open conversation error:", err);
      setError("Unable to open this conversation. Please try again.");
    } finally {
      setLoadingHistory(false);
    }
  };

  const deleteConversation = async (id: string) => {
    if (loading || loadingHistory) return;

    const confirmed = window.confirm(
      "Are you sure you want to permanently delete this conversation?"
    );

    if (!confirmed) return;

    try {
      const response = await fetch(
        `${API_BASE_URL}/conversations/${id}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error("Unable to delete conversation.");
      }

      setConversations((previous) =>
        previous.filter(
          (conversation) => conversation.conversation_id !== id
        )
      );

      if (conversationId === id) {
        setConversationId(null);
        setMessages([]);
        setQuestion("");
        setError("");
      }
    } catch (err) {
      console.error("Delete conversation error:", err);
      setError("Unable to delete conversation. Please try again.");
    }
  };

  const sendMessage = async () => {
    if (!question.trim() || loading || loadingHistory) return;

    const currentQuestion = question.trim();

    setMessages((previous) => [
      ...previous,
      { role: "user", content: currentQuestion },
    ]);

    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: currentQuestion,
          conversation_id: conversationId,
        }),
      });

      if (!response.ok) {
        throw new Error("Unable to get a response from the backend.");
      }

      const data = await response.json();

      setConversationId(data.conversation_id);

      setMessages((previous) => [
        ...previous,
        { role: "assistant", content: data.answer },
      ]);

      await fetchConversations();
    } catch (err) {
      console.error("Chat error:", err);
      setError("Unable to connect to the chatbot. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="h-screen bg-gray-100 flex flex-col overflow-hidden">

      {/* Header and Navigation */}
      <header className="bg-green-700 text-white p-4 shadow z-10">
        <div className="flex flex-wrap items-center justify-between gap-4">

          <div className="flex items-center gap-3">

            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2 rounded-lg hover:bg-green-600"
              title="Toggle sidebar"
            >
              ☰
            </button>

            <div>
              <h1 className="text-xl font-bold">
                AgriAdvisor AI
              </h1>

              <p className="text-sm text-green-100">
                Agricultural Knowledge Assistant
              </p>
            </div>

          </div>

          {/* Page Navigation */}
          <nav className="flex items-center gap-2">

            <Link
              href="/"
              className="px-4 py-2 rounded-lg bg-white text-green-800 font-semibold text-sm shadow-sm"
            >
              Chatbot
            </Link>

            <Link
              href="/disease-detection"
              className="px-4 py-2 rounded-lg text-white border border-green-300 hover:bg-green-600 font-semibold text-sm"
            >
              Disease Detection
            </Link>

          </nav>

        </div>
      </header>

      <div className="flex flex-1 min-h-0">

        {/* Sidebar */}
        {sidebarOpen && (
          <aside className="w-72 shrink-0 bg-gray-900 text-white flex flex-col">

            <div className="p-4">
              <button
                onClick={startNewChat}
                disabled={loading || loadingHistory}
                className="w-full border border-gray-600 rounded-lg px-4 py-3 text-left hover:bg-gray-800 disabled:opacity-50"
              >
                + New Chat
              </button>
            </div>

            <div className="px-4 pb-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400">
                Recent Chats
              </h2>
            </div>

            <div className="flex-1 overflow-y-auto px-2 pb-4">

              {sidebarError && (
                <p className="text-sm text-red-300 px-3 py-2">
                  {sidebarError}
                </p>
              )}

              {conversations.length === 0 && !sidebarError && (
                <p className="text-sm text-gray-400 px-3 py-4">
                  No previous conversations yet.
                </p>
              )}

              {conversations.map((conversation) => (
                <div
                  key={conversation.conversation_id}
                  className={`group flex items-center gap-1 rounded-lg mb-1 ${
                    conversationId === conversation.conversation_id
                      ? "bg-gray-800"
                      : "hover:bg-gray-800"
                  }`}
                >
                  <button
                    onClick={() =>
                      openConversation(conversation.conversation_id)
                    }
                    disabled={loading || loadingHistory}
                    className="flex-1 min-w-0 text-left p-3 disabled:opacity-50"
                  >
                    <p className="text-sm font-medium truncate">
                      {conversation.title}
                    </p>

                    <p className="text-xs text-gray-400 truncate mt-1">
                      {conversation.last_message}
                    </p>

                    <p className="text-xs text-gray-500 mt-2">
                      {new Date(conversation.updated_at).toLocaleString()}
                    </p>
                  </button>

                  <button
                    onClick={() =>
                      deleteConversation(conversation.conversation_id)
                    }
                    disabled={loading || loadingHistory}
                    title="Delete conversation"
                    aria-label={`Delete ${conversation.title}`}
                    className="shrink-0 mr-2 p-2 rounded-md text-gray-400 hover:text-red-400 hover:bg-gray-700 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 focus:opacity-100 disabled:opacity-50"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="18"
                      height="18"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <path d="M3 6h18" />
                      <path d="M8 6V4h8v2" />
                      <path d="m19 6-1 14H6L5 6" />
                      <path d="M10 11v6" />
                      <path d="M14 11v6" />
                    </svg>
                  </button>
                </div>
              ))}

            </div>
          </aside>
        )}

        {/* Main Chat Area */}
        <section className="flex-1 flex flex-col min-w-0">

          <div className="flex-1 overflow-y-auto p-4">
            <div className="max-w-4xl mx-auto bg-white rounded-xl shadow-sm p-6 min-h-full space-y-5">

              {messages.length === 0 && !loadingHistory && (
                <div className="text-center mt-20">
                  <h2 className="text-2xl font-semibold text-gray-800">
                    Welcome to AgriAdvisor AI
                  </h2>

                  <p className="text-gray-500 mt-3">
                    Ask questions about rice diseases, insect pests,
                    and crop management.
                  </p>
                </div>
              )}

              {loadingHistory && (
                <div className="text-center mt-20 text-gray-500">
                  Loading conversation...
                </div>
              )}

              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[85%] rounded-xl px-4 py-3 ${
                      message.role === "user"
                        ? "bg-green-700 text-white"
                        : "bg-gray-100 text-gray-800"
                    }`}
                  >
                    {message.role === "user" ? (
                      <p className="whitespace-pre-wrap">
                        {message.content}
                      </p>
                    ) : (
                      <div className="prose prose-sm max-w-none prose-headings:font-semibold prose-headings:text-gray-900 prose-p:my-2 prose-li:my-1 prose-strong:text-gray-900">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {message.content}
                        </ReactMarkdown>
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 rounded-xl px-4 py-3 text-gray-500 text-sm">
                    AgriAdvisor AI is thinking...
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />

            </div>
          </div>

          {/* Message Input */}
          <footer className="w-full max-w-4xl mx-auto p-4">

            {error && (
              <p className="text-red-600 text-sm mb-2">
                {error}
              </p>
            )}

            <div className="flex gap-2">

              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") sendMessage();
                }}
                placeholder="Ask your agricultural question..."
                disabled={loading || loadingHistory}
                className="flex-1 border rounded-lg px-4 py-3 bg-white text-gray-800 disabled:opacity-60"
              />

              <button
                onClick={sendMessage}
                disabled={
                  loading ||
                  loadingHistory ||
                  !question.trim()
                }
                className="bg-green-700 text-white px-6 rounded-lg hover:bg-green-800 disabled:opacity-50"
              >
                Send
              </button>

            </div>

            <p className="text-center text-xs text-gray-400 mt-2">
              AI-generated answers may need verification before
              making agricultural decisions.
            </p>

          </footer>

        </section>
      </div>
    </main>
  );
}
