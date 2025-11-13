import { LoginForm } from "components/loginForm";
import { useAuth } from "hooks/auth/auth";
import { useRouter } from "next/router";
import { useEffect, useState } from "react";

export default function LoginPage() {
  const { isAuthenticated, login } = useAuth();
  const [isError, setIsError] = useState(false);
  const router = useRouter();

  useEffect(() => {
    if (isAuthenticated) {
      router.push("/");
    }
  }, [isAuthenticated]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <LoginForm
        onSubmit={async (e) => {
          setIsError(false);
          const email = e.currentTarget.email.value as string;
          const password = e.currentTarget.password.value as string;

          const result = await login(email, password);

          if (!result) {
            setIsError(true);
          }
        }}
        formType="login"
        hasError={isError}
      />
    </div>
  );
}
