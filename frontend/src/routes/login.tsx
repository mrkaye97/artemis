import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { LoginForm } from "components/loginForm";
import { useAuth } from "hooks/auth/auth";
import { useEffect, useState } from "react";

function LoginPage() {
  const { isAuthenticated, login } = useAuth();
  const [isError, setIsError] = useState(false);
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
          try {
            setIsError(false);
            const email = e.currentTarget.email.value as string;
            const password = e.currentTarget.password.value as string;

            const result = await login(email, password);

            if (!result) {
              setIsError(true);
            }
          } catch (error) {
            console.error("Login error:", error);
            setIsError(true);
          }
        }}
        formType="login"
        hasError={isError}
      />
    </div>
  );
}

export const Route = createFileRoute("/login")({
  component: LoginPage,
});
