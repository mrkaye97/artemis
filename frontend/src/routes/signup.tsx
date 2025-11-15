import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { LoginForm } from "components/loginForm";
import { useAuth } from "hooks/auth/auth";
import { useEffect } from "react";

function SignupPage() {
  const { isAuthenticated, signup } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (isAuthenticated) {
      navigate({ to: "/" });
    }
  }, [isAuthenticated, navigate]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <LoginForm
        onSubmit={async (e) => {
          const email = e.currentTarget.email.value as string;
          const password = e.currentTarget.password.value as string;
          const firstName = e.currentTarget.firstName.value as string;

          await signup(email, password, firstName);
        }}
        formType="signup"
      />
    </div>
  );
}

export const Route = createFileRoute("/signup")({
  component: SignupPage,
});
