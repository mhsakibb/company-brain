import { useState, type FormEvent } from "react";

import { Link } from "react-router";

import {
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  UserRound,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function SignUpPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [acceptedTerms, setAcceptedTerms] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setNotice("");

    if (name.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }

    if (!EMAIL_REGEX.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    if (password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (!acceptedTerms) {
      setError("Please accept the terms before continuing.");
      return;
    }

    setNotice(
      "All registration fields are valid. Account creation will be activated after backend authentication integration."
    );
  }

  return (
    <div>

      {/* Heading */}
      <div>
        <p className="text-sm font-semibold tracking-widest text-blue-600">
          GET STARTED
        </p>

        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
          Create your account
        </h1>

        <p className="mt-3 leading-6 text-slate-500">
          Join your workspace and make company knowledge easier to access.
        </p>
      </div>

      {/* Google registration */}
      <Button
        type="button"
        variant="outline"
        className="mt-7 h-12 w-full gap-3 border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
        onClick={() =>
          setNotice(
            "Google registration will be activated after backend OAuth integration."
          )
        }
      >
        <span className="text-lg font-bold text-blue-600">G</span>
        Sign up with Google
      </Button>

      <div className="my-6 flex items-center gap-4">

        <div className="h-px flex-1 bg-slate-200" />

        <span className="text-xs font-medium text-slate-400">
          OR REGISTER WITH EMAIL
        </span>

        <div className="h-px flex-1 bg-slate-200" />

      </div>

      {/* Registration form */}
      <form onSubmit={handleSubmit} className="space-y-4">

        {/* Full name */}
        <div className="space-y-2">

          <Label htmlFor="signup-name">
            Full name
          </Label>

          <div className="relative">

            <UserRound className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />

            <Input
              id="signup-name"
              placeholder="Your full name"
              autoComplete="name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              className="h-11 pl-10"
            />

          </div>

        </div>

        {/* Email */}
        <div className="space-y-2">

          <Label htmlFor="signup-email">
            Email address
          </Label>

          <div className="relative">

            <Mail className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />

            <Input
              id="signup-email"
              type="email"
              placeholder="you@company.com"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="h-11 pl-10"
            />

          </div>

        </div>

        {/* Password */}
        <div className="space-y-2">

          <Label htmlFor="signup-password">
            Password
          </Label>

          <div className="relative">

            <LockKeyhole className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />

            <Input
              id="signup-password"
              type={showPassword ? "text" : "password"}
              placeholder="Minimum 8 characters"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="h-11 pr-12 pl-10"
            />

            <Button
              type="button"
              variant="ghost"
              className="absolute top-1/2 right-1 h-9 w-9 -translate-y-1/2 p-0 text-slate-400"
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((value) => !value)}
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </Button>

          </div>

          <p className="text-xs text-slate-400">
            Use at least 8 characters.
          </p>

        </div>

        {/* Confirm password */}
        <div className="space-y-2">

          <Label htmlFor="signup-confirm-password">
            Confirm password
          </Label>

          <div className="relative">

            <Input
              id="signup-confirm-password"
              type={showConfirmPassword ? "text" : "password"}
              placeholder="Re-enter your password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(event) =>
                setConfirmPassword(event.target.value)
              }
              className="h-11 pr-12"
            />

            <Button
              type="button"
              variant="ghost"
              className="absolute top-1/2 right-1 h-9 w-9 -translate-y-1/2 p-0 text-slate-400"
              aria-label={
                showConfirmPassword
                  ? "Hide confirmation password"
                  : "Show confirmation password"
              }
              onClick={() =>
                setShowConfirmPassword((value) => !value)
              }
            >
              {showConfirmPassword ? (
                <EyeOff size={18} />
              ) : (
                <Eye size={18} />
              )}
            </Button>

          </div>

        </div>

        {/* Terms */}
        <label className="flex cursor-pointer items-start gap-2 text-sm leading-5 text-slate-600">

          <input
            type="checkbox"
            checked={acceptedTerms}
            onChange={(event) => setAcceptedTerms(event.target.checked)}
            className="mt-1 h-4 w-4 shrink-0 accent-blue-600"
          />

          <span>
            I agree to the{" "}
            <Link to="/terms" className="font-medium text-blue-600 hover:underline">
              Terms of Service
            </Link>
            {" "}and{" "}
            <Link to="/privacy" className="font-medium text-blue-600 hover:underline">
              Privacy Policy
            </Link>.
          </span>

        </label>

        {/* Feedback */}
        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600"
          >
            {error}
          </div>
        )}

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
          Create account
          <ArrowRight className="ml-2" size={18} />
        </Button>

      </form>

      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{" "}

        <Link
          to="/login"
          className="font-semibold text-blue-600 hover:text-blue-700"
        >
          Sign in
        </Link>
      </p>

    </div>
  );
}