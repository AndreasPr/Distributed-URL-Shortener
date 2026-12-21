"use client";
import { createContext, useContext } from "react";
type Actions = {
  workspaceName: string;
  plan?: string;
  create: () => void;
  openUtm: () => void;
  setCodes: (codes: string[]) => void;
};
export const LinkActions = createContext<Actions | null>(null);
export function useLinkActions() {
  const value = useContext(LinkActions);
  if (!value) throw new Error("Links require an app shell");
  return value;
}
