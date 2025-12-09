/**
 * Screen for user authentication.
 * Provides registration and login functionality.
 */
import { useState } from "react";
import { useNavigate } from "@tanstack/react-router";
import { useRegister, useLogin } from "@/hooks/use-auth";

export const AuthScreen = () => {
  const navigate = useNavigate();
  const [signInId, setSignInId] = useState("");
  const [loginError, setLoginError] = useState("");

  const {
    mutate: register,
    isPending: isRegistering,
    error: registerError,
  } = useRegister();

  const { mutate: login, isPending: isLoggingIn } = useLogin();

  const handleRegister = () => {
    register(undefined, {
      onSuccess: (data) => {
        localStorage.setItem("userId", data.user_id);
        localStorage.setItem("isAdmin", String(data.is_admin));

        navigate({ to: "/account" });
      },
    });
  };

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanId = signInId.trim();

    if (cleanId.length !== 16) {
      setLoginError("Please enter a valid 16-character ID");
      return;
    }

    if (!/^[A-Za-z0-9]{16}$/.test(cleanId)) {
      setLoginError("ID must contain only letters and numbers");
      return;
    }

    setLoginError("");
    login(
      { user_id: cleanId },
      {
        onSuccess: (data) => {
          localStorage.setItem("userId", data.user_id);
          localStorage.setItem("isAdmin", String(data.is_admin));

          navigate({ to: "/account" });
        },
        onError: (err) => {
          setLoginError(err.message);
        },
      }
    );
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    let value = e.target.value;
    if (value.length > 16) value = value.slice(0, 16);
    setSignInId(value);
    setLoginError("");
  };

  const isPending = isRegistering || isLoggingIn;

  return (
    <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto">
      {/* Header */}
      <div className="w-full flex flex-col items-center mt-4 sm:mt-12 mb-8">
        <h1 className="text-3xl sm:text-5xl font-bold text-primary mb-2 text-center">
          Plantcare
        </h1>
        <p className="text-base sm:text-lg font-semibold text-gray-800 text-center px-4">
          Sign in or create an account to get started
        </p>
      </div>

      {/* Cards Container */}
      <div className="flex flex-col gap-4 sm:gap-6 w-full max-w-lg px-2 sm:px-0">
        {/* Register Card */}
        <div className="flex-1 bg-white rounded-lg shadow-sm p-4 sm:p-6 flex flex-col items-center">
          <h2 className="text-xl sm:text-2xl font-semibold text-gray-800 text-center mb-4">
            Register
          </h2>
          <p className="text-sm sm:text-base text-gray-600 text-center mb-6">
            The button generates a random 16-digit ID
          </p>
          <button
            onClick={handleRegister}
            disabled={isPending}
            className="w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 bg-primary text-white hover:bg-primary-hover disabled:bg-gray-400"
          >
            {isRegistering ? "Creating..." : "Create Account"}
          </button>
          {registerError && (
            <p className="text-red-500 text-sm mt-4 text-center">
              {registerError.message}
            </p>
          )}
        </div>

        {/* Login Card */}
        <div className="flex-1 bg-white rounded-lg shadow-sm p-4 sm:p-6 flex flex-col items-center">
          <h2 className="text-xl sm:text-2xl font-semibold text-gray-800 text-center mb-4">
            Login
          </h2>
          <p className="text-sm sm:text-base text-gray-600 text-center mb-6">
            Enter your 16-digit ID to access your account
          </p>
          <form
            onSubmit={handleLogin}
            className="flex flex-col items-center w-full"
          >
            <input
              type="text"
              value={signInId}
              onChange={handleInputChange}
              placeholder="Enter your ID"
              className="w-full max-w-[280px] px-4 py-3 border border-gray-300 rounded-lg text-center text-base font-mono tracking-wider focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all placeholder:text-gray-400"
            />
            {loginError && (
              <p className="text-red-500 text-sm mt-3 text-center">
                {loginError}
              </p>
            )}
            <button
              type="submit"
              disabled={isPending}
              className="mt-4 w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5] disabled:bg-gray-400"
            >
              {isLoggingIn ? "Signing in..." : "Sign In"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
