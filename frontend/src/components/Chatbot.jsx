import {
    useEffect,
    useRef,
    useState
} from "react";

import api, { streamChat } from "../api/api";


export default function Chatbot({ onLogout }) {

    const [sessions, setSessions] = useState([]);

    const [activeSession, setActiveSession] = useState(null);

    const [messages, setMessages] = useState([]);

    const [message, setMessage] = useState("");

    const [assistantType, setAssistantType] = useState("hrms");

    const [loading, setLoading] = useState(false);

    const [error, setError] = useState("");

    const bottomRef = useRef(null);

    const abortRef = useRef(null);


    const loadSessions = async () => {

        const response = await api.get(
            "/api/chatbot/sessions"
        );

        setSessions(response.data.data);
    };


    useEffect(() => {

        loadSessions().catch(() => {
            setError("Unable to load conversations");
        });

        return () => abortRef.current?.abort();

    }, []);


    useEffect(() => {

        bottomRef.current?.scrollIntoView({
            behavior: "smooth"
        });

    }, [messages]);


    const loadHistory = async (sessionId) => {

        const response = await api.get(
            `/api/chatbot/sessions/${sessionId}/history`
        );

        setMessages(response.data.data);

        setActiveSession(sessionId);
    };


    const selectSession = async (sessionId) => {

        setLoading(true);
        setError("");

        try {

            await loadHistory(sessionId);

        } catch {

            setError("Unable to load conversation");

        } finally {

            setLoading(false);
        }
    };


    const createSession = async () => {

        setLoading(true);
        setError("");

        try {

            const response = await api.post(
                "/api/chatbot/sessions",
                {
                    title: "New Conversation",
                    assistant_type: assistantType
                }
            );

            const session = response.data.data;

            setActiveSession(session._id);

            setMessages([]);

            await loadSessions();

        } catch {

            setError("Unable to create conversation");

        } finally {

            setLoading(false);
        }
    };


    const sendMessage = async (event) => {

        event.preventDefault();

        const question = message.trim();

        if (!question || !activeSession || loading) {
            return;
        }

        const sessionId = activeSession;

        setLoading(true);

        setError("");

        setMessage("");

        setMessages(previous => [
            ...previous,
            {
                role: "user",
                content: question
            },
            {
                role: "model",
                content: ""
            }
        ]);

        const controller = new AbortController();

        abortRef.current = controller;

        try {

            await streamChat(
                sessionId,
                question,
                chunk => {

                    setMessages(previous => {

                        const updated = [...previous];

                        const last = updated.length - 1;

                        updated[last] = {
                            ...updated[last],
                            content: updated[last].content + chunk
                        };

                        return updated;
                    });
                },
                controller.signal
            );

            await loadSessions();

        } catch (err) {

            if (err.name !== "AbortError") {

                setError(err.message);

                // Reload only successfully saved messages.
                await loadHistory(sessionId).catch(() => {});
            }

        } finally {

            abortRef.current = null;

            setLoading(false);
        }
    };


    const deleteSession = async () => {

        if (!activeSession) return;

        if (!window.confirm("Delete this conversation?")) {
            return;
        }

        setLoading(true);

        try {

            await api.delete(
                `/api/chatbot/sessions/${activeSession}`
            );

            setActiveSession(null);

            setMessages([]);

            await loadSessions();

        } catch {

            setError("Unable to delete conversation");

        } finally {

            setLoading(false);
        }
    };


    return (

        <div className="chat-layout">

            <aside className="chat-sidebar">

                <h5>Gemini AI Assistant</h5>

                <select
                    className="form-select my-3"
                    value={assistantType}
                    disabled={loading}
                    onChange={e => setAssistantType(e.target.value)}
                >
                    <option value="general">General Assistant</option>
                    <option value="hrms">HRMS Assistant</option>
                    <option value="programming">Programming Assistant</option>
                    <option value="technical">Technical Assistant</option>
                </select>

                <button
                    className="btn btn-primary w-100 mb-3"
                    onClick={createSession}
                    disabled={loading}
                >
                    + New Chat
                </button>

                <div className="session-list">

                    {sessions.map(session => (

                        <button
                            key={session._id}
                            className={`btn w-100 text-start mb-2 ${
                                activeSession === session._id
                                    ? "btn-primary"
                                    : "btn-light"
                            }`}
                            disabled={loading}
                            onClick={() => selectSession(session._id)}
                        >
                            {session.title}
                        </button>
                    ))}

                </div>

                <button
                    className="btn btn-outline-danger mt-auto"
                    onClick={onLogout}
                >
                    Logout
                </button>

            </aside>

            <main className="chat-main">

                <header className="chat-header">

                    <strong>AI Business Assistant</strong>

                    {activeSession && (

                        <button
                            className="btn btn-sm btn-outline-danger"
                            disabled={loading}
                            onClick={deleteSession}
                        >
                            Delete Chat
                        </button>
                    )}

                </header>

                {error && (
                    <div className="alert alert-danger m-2">
                        {error}
                    </div>
                )}

                <div className="chat-messages">

                    {!activeSession && (
                        <div className="text-center text-muted mt-5">
                            Create a conversation to get started.
                        </div>
                    )}

                    {messages.map((item, index) => (

                        <div
                            key={index}
                            className={`message-row ${item.role}`}
                        >

                            <div className="message-bubble">

                                <small className="fw-bold d-block mb-1">
                                    {item.role === "user"
                                        ? "You"
                                        : "Gemini"}
                                </small>

                                {item.content || "Generating..."}

                            </div>

                        </div>
                    ))}

                    <div ref={bottomRef} />

                </div>

                <form
                    className="chat-input"
                    onSubmit={sendMessage}
                >

                    <input
                        className="form-control"
                        placeholder="Ask anything..."
                        value={message}
                        onChange={e => setMessage(e.target.value)}
                        disabled={!activeSession || loading}
                    />

                    <button
                        className="btn btn-primary"
                        disabled={
                            !activeSession ||
                            loading ||
                            !message.trim()
                        }
                    >
                        {loading ? "Wait..." : "Send"}
                    </button>

                </form>

            </main>

        </div>
    );
}