import { useState, type FormEvent } from "react";

import { Eye, EyeOff } from "lucide-react";
import { Link, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { useBrain } from "@/context/useBrain";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function SignInPage() {
  const navigate = useNavigate();
  const { signIn, signInWithGoogle } = useBrain();

  const [email, setEmail] = useState("mhsakib@gmail.com");
  const [password, setPassword] = useState("12345678");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (!EMAIL_REGEX.test(email.trim())) {
      setError("Please enter a valid work email address.");
      return;
    }

    if (!password) {
      setError("Please enter your password.");
      return;
    }

    const result = signIn(email, password);
    if (!result.ok) {
      setError(result.error ?? "Unable to sign in.");
      return;
    }

    navigate("/app/ask");
  }

  function handleGoogleSignIn() {
    signInWithGoogle();
    navigate("/app/ask");
  }

  return (
    <div className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-sm sm:p-8">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-slate-900">
          Sign in
        </h1>
        <p className="mt-1 text-[13.5px] text-slate-500">
          Use your work account to open the company brain.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div className="space-y-1.5">
          <Label
            htmlFor="signin-email"
            className="text-xs font-medium text-slate-700"
          >
            Work email
          </Label>
          <Input
            id="signin-email"
            type="email"
            placeholder="mhsakib@gmail.com"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="h-10 rounded-lg border-slate-200 bg-white px-3 text-sm text-slate-900"
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <Label
              htmlFor="signin-password"
              className="text-xs font-medium text-slate-700"
            >
              Password
            </Label>
            <Link
              to="/forgot-password"
              className="text-xs font-medium text-[#164470] hover:underline"
            >
              Forgot password?
            </Link>
          </div>

          <div className="relative">
            <Input
              id="signin-password"
              type={showPassword ? "text" : "password"}
              placeholder="Enter your password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="h-10 rounded-lg border-slate-200 bg-white pr-10 pl-3 text-sm text-slate-900"
            />
            <button
              type="button"
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((prev) => !prev)}
              className="absolute top-1/2 right-2.5 -translate-y-1/2 rounded p-1 text-slate-400 transition hover:text-slate-600"
            >
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-600"
          >
            {error}
          </div>
        )}

        <Button
          type="submit"
          className="h-10 w-full rounded-lg bg-[#164470] text-sm font-medium text-white hover:bg-[#12385d]"
        >
          Continue
        </Button>
      </form>

      <div className="my-4 flex items-center gap-3">
        <Separator className="flex-1" />
        <span className="text-xs text-slate-400">or</span>
        <Separator className="flex-1" />
      </div>

      <Button
        type="button"
        variant="outline"
        onClick={handleGoogleSignIn}
        className="h-10 w-full gap-2.5 rounded-lg border-slate-200 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
      >
        <GoogleGlyph />
        Continue with Google
      </Button>

      <p className="mt-5 text-center text-xs text-slate-500">
        No account?{" "}
        <Link
          to="/register"
          className="font-medium text-[#164470] hover:underline"
        >
          Create one
        </Link>
        {" · "}
        <span className="text-slate-400">Demo: mhsakib@gmail.com</span>
      </p>
    </div>
  );
}

function GoogleGlyph() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      className="h-4 w-4 shrink-0"
    >
      <path
        fill="#4285F4"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
      />
      <path
        fill="#34A853"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="#FBBC05"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
      />
      <path
        fill="#EA4335"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  );
}
