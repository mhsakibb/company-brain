import { useState, type FormEvent } from "react";

import { Eye, EyeOff } from "lucide-react";
import { Link, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { useBrain } from "@/context/useBrain";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function SignUpPage() {
  const navigate = useNavigate();
  const { signUp, signInWithGoogle } = useBrain();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (name.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }

    if (!EMAIL_REGEX.test(email.trim())) {
      setError("Please enter a valid work email address.");
      return;
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    const result = await signUp(name, email, password);
    setIsSubmitting(false);

    if (!result.ok) {
      setError(result.error ?? "Unable to create account.");
      return;
    }

    navigate("/app/ask");
  }

  return (
    <div className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-sm sm:p-8">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-slate-900">
          Create account
        </h1>
        <p className="mt-1 text-[13.5px] text-slate-500">
          Create a workspace account with isolated document access.
        </p>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="mt-5 space-y-3.5">
        <div className="space-y-1.5">
          <Label
            htmlFor="signup-name"
            className="text-xs font-medium text-slate-700"
          >
            Full name
          </Label>
          <Input
            id="signup-name"
            placeholder="Your full name"
            autoComplete="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            className="h-10 rounded-lg border-slate-200 bg-white px-3 text-sm"
          />
        </div>

        <div className="space-y-1.5">
          <Label
            htmlFor="signup-email"
            className="text-xs font-medium text-slate-700"
          >
            Work email
          </Label>
          <Input
            id="signup-email"
            type="email"
            placeholder="name@company.com"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="h-10 rounded-lg border-slate-200 bg-white px-3 text-sm"
          />
        </div>

        <div className="space-y-1.5">
          <Label
            htmlFor="signup-password"
            className="text-xs font-medium text-slate-700"
          >
            Password
          </Label>
          <div className="relative">
            <Input
              id="signup-password"
              type={showPassword ? "text" : "password"}
              placeholder="Minimum 8 characters"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="h-10 rounded-lg border-slate-200 bg-white pr-10 pl-3 text-sm"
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

        <div className="space-y-1.5">
          <Label
            htmlFor="signup-confirm"
            className="text-xs font-medium text-slate-700"
          >
            Confirm password
          </Label>
          <Input
            id="signup-confirm"
            type="password"
            placeholder="Re-enter password"
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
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

        <Button
          type="submit"
          disabled={isSubmitting}
          className="h-10 w-full rounded-lg bg-[#164470] text-sm font-medium text-white hover:bg-[#12385d]"
        >
          {isSubmitting ? "Creating account..." : "Create account"}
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
        onClick={signInWithGoogle}
        className="h-10 w-full rounded-lg border-slate-200 bg-white text-sm font-medium text-slate-700 hover:bg-slate-50"
      >
        Continue with Google
      </Button>

      <p className="mt-5 text-center text-xs text-slate-500">
        Already have an account?{" "}
        <Link
          to="/login"
          className="font-medium text-[#164470] hover:underline"
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}
