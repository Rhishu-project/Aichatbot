import { useState } from "react";
import api from "../api/api";

export default function Auth({ onLogin }) {

    const [registerMode, setRegisterMode] = useState(false);

    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");
    const [loading, setLoading] = useState(false);

    const submit = async (event) => {

        event.preventDefault();

        setError("");
        setNotice("");
        setLoading(true);

        try {

            if (registerMode) {

                await api.post("/api/auth/register", {
                    name,
                    email,
                    password
                });

                setRegisterMode(false);
                setPassword("");
                setNotice("Registration successful. Please log in.");

            } else {

                const response = await api.post(
                    "/api/auth/login",
                    { email, password }
                );

                onLogin(response.data.data.token);
            }

        } catch (err) {

            const detail = err.response?.data?.detail;

            setError(
                typeof detail === "string"
                    ? detail
                    : "Please check your details."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="container py-5">

            <div
                className="card p-4 mx-auto"
                style={{ maxWidth: 420 }}
            >

                <h3>Gemini AI Assistant</h3>

                <h5 className="mb-3">
                    {registerMode ? "Register" : "Login"}
                </h5>

                {error && (
                    <div className="alert alert-danger">
                        {error}
                    </div>
                )}

                {notice && (
                    <div className="alert alert-success">
                        {notice}
                    </div>
                )}

                <form onSubmit={submit}>

                    {registerMode && (
                        <input
                            className="form-control mb-3"
                            placeholder="Full name"
                            value={name}
                            onChange={e => setName(e.target.value)}
                            required
                        />
                    )}

                    <input
                        type="email"
                        className="form-control mb-3"
                        placeholder="Email"
                        value={email}
                        onChange={e => setEmail(e.target.value)}
                        required
                    />

                    <input
                        type="password"
                        className="form-control mb-3"
                        placeholder="Password"
                        value={password}
                        onChange={e => setPassword(e.target.value)}
                        required
                    />

                    <button
                        className="btn btn-primary w-100"
                        disabled={loading}
                    >
                        {loading
                            ? "Please wait..."
                            : registerMode
                                ? "Register"
                                : "Login"}
                    </button>

                </form>

                <button
                    className="btn btn-link mt-2"
                    disabled={loading}
                    onClick={() => {
                        setRegisterMode(!registerMode);
                        setError("");
                        setNotice("");
}}
                >
                    {registerMode ? "Already registered? Login" : "Create an account"}
                </button>

            </div>

        </div>
    );
}