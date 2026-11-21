import type { Metadata } from "next";
import { MethodsView } from "@/components/methods/MethodsView";

export const metadata: Metadata = { title: "Methods" };

export default function MethodsPage() {
  return <MethodsView />;
}
