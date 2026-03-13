import { useState, useEffect, createContext, useContext } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocation } from 'wouter';
import { 
  loginUser, 
  registerUser, 
  getCurrentUser,
  LoginRequest,
  RegisterRequest,
  UserInfo
} from '@workspace/api-client-react';

const TOKEN_KEY = 'edu_analytics_token';

export function getAuthToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function removeAuthToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function getAuthHeaders() {
  const token = getAuthToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export function useAuth() {
  const [, setLocation] = useLocation();
  const queryClient = useQueryClient();
  const [token, setTokenState] = useState<string | null>(getAuthToken());

  // Automatically fetch user if token exists
  const { data: user, isLoading: isUserLoading, error: userError } = useQuery({
    queryKey: ['/api/auth/me', token],
    queryFn: async () => {
      if (!token) return null;
      try {
        return await getCurrentUser({ headers: getAuthHeaders() });
      } catch (err) {
        removeAuthToken();
        setTokenState(null);
        throw err;
      }
    },
    enabled: !!token,
    retry: false,
  });

  const loginMutation = useMutation({
    mutationFn: async (data: LoginRequest) => {
      return await loginUser(data);
    },
    onSuccess: (data) => {
      setTokenState(data.access_token);
      setAuthToken(data.access_token);
      queryClient.invalidateQueries({ queryKey: ['/api/auth/me'] });
      setLocation('/dashboard');
    },
  });

  const registerMutation = useMutation({
    mutationFn: async (data: RegisterRequest) => {
      return await registerUser(data);
    },
    onSuccess: () => {
      setLocation('/login');
    },
  });

  const logout = () => {
    removeAuthToken();
    setTokenState(null);
    queryClient.setQueryData(['/api/auth/me', null], null);
    queryClient.clear();
    setLocation('/login');
  };

  return {
    user,
    token,
    isLoading: isUserLoading,
    isAuthenticated: !!user && !!token,
    login: loginMutation.mutateAsync,
    isLoggingIn: loginMutation.isPending,
    loginError: loginMutation.error,
    register: registerMutation.mutateAsync,
    isRegistering: registerMutation.isPending,
    registerError: registerMutation.error,
    logout,
  };
}
