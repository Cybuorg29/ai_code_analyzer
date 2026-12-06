import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RepoAtlas — GitHub Repository Documentation & Knowledge Base",
  description:
    "Automatically document GitHub repositories: architecture diagrams, execution workflows, module graphs, function docs, and AI knowledge base Q&A.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#090d16] text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
