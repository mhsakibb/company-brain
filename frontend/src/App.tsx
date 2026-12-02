import {
  Navigate,
  Route,
  Routes,
} from "react-router";

import AuthLayout from "@/components/auth/AuthLayout";

import SignInPage from "@/pages/auth/SignInPage";
import SignUpPage from "@/pages/auth/SignUpPage";
import ForgotPasswordPage from "@/pages/auth/ForgotPasswordPage";

export default function App() {
  return (
    <Routes>

      <Route element={<AuthLayout />}>

        <Route
          index
          element={<Navigate to="/login" replace />}
        />

        <Route
          path="/login"
          element={<SignInPage />}
        />

        <Route
          path="/register"
          element={<SignUpPage />}
        />

        <Route
          path="/forgot-password"
          element={<ForgotPasswordPage />}
        />

      </Route>

      {/* Unknown URLs */}
      <Route
        path="*"
        element={<Navigate to="/login" replace />}
      />

    </Routes>
  );
}