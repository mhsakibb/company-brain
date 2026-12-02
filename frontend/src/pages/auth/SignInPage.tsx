import { useState, type FormEvent } from "react";

import { Link } from "react-router";

import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function SignInPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (!EMAIL_REGEX.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setNotice(
      "Your form is valid. Secure sign-in will be activated when the authentication backend is connected."
    );
  }

  return (
    <div>

      {/* Heading */}
      <div>
        <p className="text-sm font-semibold tracking-widest text-blue-600">
          WELCOME BACK
        </p>

        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
          Sign in to your workspace
        </h1>

        <p className="mt-3 leading-6 text-slate-500">
          Enter your details to access your company knowledge.
        </p>
      </div>

      {/* Google sign in */}
      <Button
        type="button"
        variant="outline"
        className="mt-8 h-12 w-full gap-3 border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
        onClick={() =>
          setNotice(
            "Google authentication will be activated after backend OAuth integration."
          )
        }
      >
        <span className="text-lg font-bold text-blue-600">G</span>
        Continue with Google
      </Button>

      {/* Separator */}
      <div className="my-7 flex items-center gap-4">

        <Separator className="flex-1" />

        <span className="text-xs font-medium text-slate-400">
          OR CONTINUE WITH EMAIL
        </span>

        <Separator className="flex-1" />

      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-5">

        {/* Email */}
        <div className="space-y-2">

          <Label htmlFor="signin-email">
            Email address
          </Label>

          <div className="relative">

            <Mail className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />

            <Input
              id="signin-email"
              type="email"
              placeholder="you@company.com"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="h-12 pl-10"
            />

          </div>

        </div>

        {/* Password */}
        <div className="space-y-2">

          <div className="flex items-center justify-between">
            <Label htmlFor="signin-password">
              Password
            </Label>

            <Link
              to="/forgot-password"
              className="text-sm font-medium text-blue-600 hover:text-blue-700"
            >
              Forgot password?
            </Link>
          </div>

          <div className="relative">

            <LockKeyhole className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />

            <Input
              id="signin-password"
              type={showPassword ? "text" : "password"}
              placeholder="Enter your password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="h-12 pr-12 pl-10"
            />

            <Button
              type="button"
              variant="ghost"
              className="absolute top-1/2 right-1 h-9 w-9 -translate-y-1/2 p-0 text-slate-400"
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((value) => !value)}
            >
              {showPassword ? (
                <EyeOff size={18} />
              ) : (
                <Eye size={18} />
              )}
            </Button>

          </div>

        </div>

        {/* Remember me */}
        <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-600">

          <input
            type="checkbox"
            checked={rememberMe}
            onChange={(event) => setRememberMe(event.target.checked)}
            className="h-4 w-4 accent-blue-600"
          />

          Remember me

        </label>

        {/* Error */}
        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600"
          >
            {error}
          </div>
        )}

        {/* Notice */}
        {notice && (
          <div
            role="status"
            className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-700"
          >
            {notice}
          </div>
        )}

        {/* Submit */}
        <Button
          type="submit"
          className="h-12 w-full bg-blue-600 font-semibold text-white hover:bg-blue-700"
        >
          Sign in
          <ArrowRight className="ml-2" size={18} />
        </Button>

      </form>

      {/* Registration link */}
      <p className="mt-8 text-center text-sm text-slate-500">
        Don't have an account?{" "}

        <Link
          to="/register"
          className="font-semibold text-blue-600 hover:text-blue-700"
        >
          Create account
        </Link>
      </p>

    </div>
  );
}