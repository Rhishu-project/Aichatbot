import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL;

const api = axios.create({
    baseURL: API_URL,
    headers: {
        "Content-Type": "application/json"
    }
});

api.interceptors.request.use((config) => {

    const token = sessionStorage.getItem("token");

    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
});

api.interceptors.response.use(
    response => response,
    error => {

        if (error.response?.status === 401) {

            sessionStorage.removeItem("token");

            window.dispatchEvent(
                new Event("auth-expired")
            );
        }

        return Promise.reject(error);
    }
);

export default api;

export async function streamChat(sessionId,message,onChunk,signal) {

    const token = sessionStorage.getItem("token");

    const response = await fetch(
        `${API_URL}/api/chatbot/sessions/${sessionId}/stream`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${token}`
            },
            body: JSON.stringify({ message }),
            signal
        }
    );

    if (response.status === 401) {

        sessionStorage.removeItem("token");

        window.dispatchEvent(
            new Event("auth-expired")
        );
    }

    if (!response.ok || !response.body) {

        throw new Error("Unable to generate response");
    }

    const reader = response.body.getReader();

    const decoder = new TextDecoder();

    let buffer = "";

    let completed = false;

    try {

        while (true) {

            const { done, value } = await reader.read();

            if (done) break;

            buffer += decoder.decode(
                value,
                { stream: true }
            );

            const events = buffer.split("\n\n");

            buffer = events.pop() || "";

            for (const event of events) {

                const lines = event.split("\n");

                const eventType = lines
                    .find(line => line.startsWith("event:"))
                    ?.slice(6)
                    .trim();

                const data = lines
                    .filter(line => line.startsWith("data:"))
                    .map(line => line.slice(5).trimStart())
                    .join("\n");

                if (!data) continue;

                const parsed = JSON.parse(data);

                if (eventType === "message") {

                    onChunk(parsed.text);
                }

                if (eventType === "error") {

                    throw new Error(parsed.message);
                }

                if (eventType === "done") {

                    completed = true;
                    return;
                }
            }
        }

        if (!completed) {

            throw new Error("Stream ended unexpectedly");
        }

    } finally {

        await reader.cancel().catch(() => {});
        reader.releaseLock();
    }
}