import { useState, type FormEvent } from "react";

import { ArrowLeft } from "lucide-react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("mhsakib@gmail.com");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");

    if (!EMAIL_REGEX.test(email.trim())) {
      setError("Please enter a valid work email address.");
      return;
    }

    setNotice(
      `Password reset instructions prepared for ${email.trim()}. Connect your backend mail service to dispatch live reset links.`
    );
  }

  return (
    <div className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-sm sm:p-8">
      <Link
        to="/login"
        className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 transition hover:text-[#164470]"
      >
        <ArrowLeft size={14} />
        Back to sign in
      </Link>

      <div className="mt-4">
        <h1 className="text-[22px] font-semibold tracking-tight text-slate-900">
          Reset password
        </h1>
        <p className="mt-1 text-[13.5px] text-slate-500">
          Enter your work email address to initiate account recovery.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div className="space-y-1.5">
          <Label
            htmlFor="reset-email"
            className="text-xs font-medium text-slate-700"
          >
            Work email
          </Label>
          <Input
            id="reset-email"
            type="email"
            placeholder="mhsakib@gmail.com"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="h-10 rounded-lg border-slate-200 bg-white px-3 text-sm"
          />
        </div>

        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-600"
          >
            {error}
          </div>
        )}

        {notice && (
          <div
            role="status"
            className="rounded-lg border border-blue-200 bg-[#edf3f9] px-3 py-2 text-xs text-[#164470]"
          >
            {notice}
          </div>
        )}

        <Button
          type="submit"
          className="h-10 w-full rounded-lg bg-[#164470] text-sm font-medium text-white hover:bg-[#12385d]"
        >
          Continue
        </Button>
      </form>
    </div>
  );
}
