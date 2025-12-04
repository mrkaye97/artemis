import { useQueryClient } from "@tanstack/react-query";
import { apiClient } from "common/api/api";
import { jwtDecode } from "jwt-decode";
import { useNavigate, useLocation } from "@tanstack/react-router";
import { createContext, useContext, useEffect, useMemo, useState } from "react";

type DecodedToken =
  | {
      isAuthenticated: boolean;
      userId: string;
    }
  | {
      isAuthenticated: false;
      userId: null;
    };

const parseJWT = (token: string | null): DecodedToken => {
  if (!token) {
    return {
      isAuthenticated: false,
      userId: null,
    };
  }

  try {
    const decoded = jwtDecode(token);

    const exp = decoded.exp ? new Date(decoded.exp * 1000) : null;
    const userId = decoded.sub || null;

    if (!exp || !userId) {
      return {
        isAuthenticated: false,
        userId: null,
      };
    }

    if (exp && exp < new Date()) {
      return {
        isAuthenticated: false,
        userId: null,
      };
    }

    return {
      isAuthenticated: true,
      userId,
    };
  } catch {
    return {
      isAuthenticated: false,
      userId: null,
    };
  }
};

function useAuthInner() {
  const [isLoading, setIsLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [_localStorage, _setLocalStorage] = useState<Storage>();
  const navigate = useNavigate();
  const location = useLocation();
  const pathname = location.pathname;

  useEffect(() => {
    const ls = window.localStorage;
    const lt = ls.getItem("artemis_auth_token") ?? "";

    _setLocalStorage(ls);

    if (
      !lt &&
      pathname !== "/signup" &&
      pathname !== "/login" &&
      !pathname.startsWith("/postings/") &&
      !pathname.startsWith("/companies/")
    ) {
      navigate({ to: "/login" });
      setIsLoading(false);
      return;
    }

    setToken(lt);
    setIsLoading(false);
  }, [navigate, pathname]);

  const { isAuthenticated, userId } = useMemo(() => {
    return parseJWT(token);
  }, [token]);

  const queryClient = useQueryClient();

  const loginMutation = apiClient.useMutation("post", "/api/login", {
    throwOnError: false,
  });
  const signupMutation = apiClient.useMutation("post", "/api/register", {
    throwOnError: false,
  });

  const setAuthMetadata = async ({ tk }: { tk: string }) => {
    _localStorage?.setItem("artemis_auth_token", tk);

    setToken(tk);

    await queryClient.invalidateQueries();
  };

  const clearAuthMetadata = async () => {
    setToken(null);
    _localStorage?.removeItem("artemis_auth_token");

    await queryClient.invalidateQueries();
  };

  const login = async (email: string, password: string) => {
    try {
      const formData = new URLSearchParams();
      formData.append("username", email);
      formData.append("password", password);

      const result = await loginMutation.mutateAsync({
        // eslint-disable-next-line  @typescript-eslint/no-explicit-any
        body: formData as any,
        bodySerializer: () => formData.toString(),
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
      });

      if (result.token_type && result.access_token) {
        await setAuthMetadata({
          tk: result.access_token,
        });

        navigate({ to: "/" });

        return true;
      }

      return false;
    } catch {
      await clearAuthMetadata();
      return false;
    }
  };

  const logout = async () => {
    await clearAuthMetadata();

    navigate({ to: "/login" });
  };

  const signup = async (email: string, password: string, firstName: string) => {
    try {
      const result = await signupMutation.mutateAsync({
        body: {
          email,
          password,
          first_name: firstName,
        },
      });

      if (result.token_type && result.access_token) {
        await setAuthMetadata({
          tk: result.access_token,
        });

        navigate({ to: "/" });

        return true;
      }

      return false;
    } catch {
      await clearAuthMetadata();

      return false;
    }
  };

  const createAuthHeader = () => {
    if (!token) {
      return {};
    }

    return {
      Authorization: `Bearer ${token}`,
    };
  };

  return {
    isAuthenticated,
    login,
    logout,
    signup,
    createAuthHeader,
    userId,
    isLoading,
  };
}

const AuthContext = createContext<ReturnType<typeof useAuthInner> | null>(null);

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const auth = useAuthInner();
  return <AuthContext.Provider value={auth}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context)
    throw new Error("useAuthContext must be used within AuthProvider");
  return context;
};
