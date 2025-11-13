import { useQueryClient } from "@tanstack/react-query";
import { apiClient } from "common/api/api";
import { jwtDecode } from "jwt-decode";
import { useRouter } from "next/router";
import { createContext, useContext, useEffect, useMemo, useState } from "react";

export type AccessToken = string;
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
    console.log("[Auth] parseJWT: No token provided");
    return {
      isAuthenticated: false,
      userId: null,
    };
  }

  try {
    const decoded = jwtDecode(token);
    console.log("[Auth] parseJWT: Decoded token:", decoded);

    const iat = decoded.iat ? new Date(decoded.iat * 1000) : null;
    const exp = decoded.exp ? new Date(decoded.exp * 1000) : null;
    const userId = decoded.sub || null;

    console.log("[Auth] parseJWT: Extracted claims:", {
      iat: iat?.toISOString(),
      exp: exp?.toISOString(),
      userId,
      now: new Date().toISOString(),
      isExpired: exp ? exp < new Date() : "no exp"
    });

    if (!exp || !userId) {
      console.log("[Auth] parseJWT: Missing required claims (exp or sub)");
      return {
        isAuthenticated: false,
        userId: null,
      };
    }

    if (exp && exp < new Date()) {
      console.log("[Auth] parseJWT: Token is expired");
      return {
        isAuthenticated: false,
        userId: null,
      };
    }

    console.log("[Auth] parseJWT: Token is valid");
    return {
      isAuthenticated: true,
      userId,
    };
  } catch (error) {
    console.log("[Auth] parseJWT: Error decoding token:", error);
    return {
      isAuthenticated: false,
      userId: null,
    };
  }
};

export function useAuthInner() {
  const [isLoading, setIsLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [_localStorage, _setLocalStorage] = useState<Storage>();
  const router = useRouter();

  useEffect(() => {
    const ls = window.localStorage;
    const lt = ls.getItem("artemis_auth_token") ?? "";

    console.log("[Auth] Initializing auth hook, token from localStorage:", lt ? "present" : "absent");

    _setLocalStorage(ls);

    if (!lt) {
      console.log("[Auth] No token found, redirecting to login");
      router.push("/login");
      setIsLoading(false);
      return;
    }

    console.log("[Auth] Token found, setting token state");
    setToken(lt);
    setIsLoading(false);
  }, [router]);

  const { isAuthenticated, userId } = useMemo(() => {
    const result = parseJWT(token);
    console.log("[Auth] Parsed JWT:", { token: token ? "present" : "null", isAuthenticated: result.isAuthenticated, userId: result.userId });
    return result;
  }, [token]);

  const queryClient = useQueryClient();

  const loginMutation = apiClient.useMutation("post", "/api/login");
  const signupMutation = apiClient.useMutation("post", "/api/register");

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
      const result = await loginMutation.mutateAsync({
        body: { username: email, password },
      });

      if (result.token_type && result.access_token) {
        await setAuthMetadata({
          tk: result.access_token,
        });

        router.push("/");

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

    router.push("/login");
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

        router.push("/");

        return true;
      }

      return false;
    } catch {
      await clearAuthMetadata();

      return false;
    }
  };

  const createAuthHeader = () => {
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

export const AuthContext = createContext<ReturnType<
  typeof useAuthInner
> | null>(null);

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
