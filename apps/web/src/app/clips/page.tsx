import type { Metadata } from "next";
import { ClipLibrary } from "@/components/clips/ClipLibrary";

export const metadata: Metadata = {
  title: "Clip library",
  description: "Real batting shots run through the BatIQ pipeline: the key moments it found and the measurements it was sure enough to show.",
};

export default function ClipsPage() {
  return <ClipLibrary />;
}
