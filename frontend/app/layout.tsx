import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Human Data Platform",
  description: "Enterprise human data operations, annotation, review, and quality management",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
