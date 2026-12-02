import { useState, type FormEvent } from "react";

import { Link } from "react-router";

import {
  ArrowLeft,
  ArrowRight,
  Mail,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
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

    setNotice(
      "Your email is valid. Password reset emails will be enabled after backend and email-service integration."
    );
  }

  return (
    <div>

      <Link
        to="/login"
        className="mb-10 inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-blue-600"
      >
        <ArrowLeft size={17} />
        Back to sign in
      </Link>

      <div className="mb-8">

        <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
          <Mail size={26} />
        </div>

        <p className="text-sm font-semibold tracking-widest text-blue-600">
          ACCOUNT RECOVERY
        </p>

        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
          Forgot your password?
        </h1>

        <p className="mt-3 leading-6 text-slate-500">
          Enter the email address associated with your account.
          We'll use it to initiate the password reset process.
        </p>

      </div>

      <form onSubmit={handleSubmit} className="space-y-5">

        <div className="space-y-2">

          <Label htmlFor="reset-email">
            Email address
          </Label>

          <Input
            id="reset-email"
            type="email"
            placeholder="you@company.com"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="h-12"
          />

        </div>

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

        <Button
          type="submit"
          className="h-12 w-full bg-blue-600 font-semibold text-white hover:bg-blue-700"
        >
          Continue
          <ArrowRight className="ml-2" size={18} />
        </Button>

      </form>

      <p className="mt-8 text-center text-sm text-slate-500">
        Remember your password?{" "}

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