import {
  Navigate,
  Route,
  Routes,
} from "react-router";

import AuthLayout from "@/components/auth/AuthLayout";
import AppLayout from "@/components/layout/AppLayout";

import SignInPage from "@/pages/auth/SignInPage";
import SignUpPage from "@/pages/auth/SignUpPage";
import ForgotPasswordPage from "@/pages/auth/ForgotPasswordPage";

import AskPage from "@/pages/app/AskPage";
import DocumentsPage from "@/pages/app/DocumentsPage";
import UploadPage from "@/pages/app/UploadPage";
import OperationsPage from "@/pages/app/OperationsPage";

export default function App() {
  return (
    <Routes>

      {/* Authentication routes */}
      <Route element={<AuthLayout />}>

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

      {/* Main application routes */}
      <Route path="/app" element={<AppLayout />}>

        <Route
          index
          element={<Navigate to="ask" replace />}
        />

        <Route
          path="ask"
          element={<AskPage />}
        />

        <Route
          path="documents"
          element={<DocumentsPage />}
        />

        <Route
          path="upload"
          element={<UploadPage />}
        />

        <Route
          path="operations"
          element={<OperationsPage />}
        />

      </Route>

      {/* Unknown routes */}
      <Route
        path="*"
        element={<Navigate to="/login" replace />}
      />

    </Routes>
  );
}