import { create } from "zustand";

interface AuthState {
  token: string | null;
  ready: boolean;
  setToken: (token: string | null) => void;
  setReady: (ready: boolean) => void;
}

export const useAuth = create<AuthState>((set) => ({
  token: null,
  ready: false,
  setToken: (token) => {
    if (token) sessionStorage.setItem("sp_token", token);
    else sessionStorage.removeItem("sp_token");
    set({ token, ready: true });
  },
  setReady: (ready) => set({ ready }),
}));
