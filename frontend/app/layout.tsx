import "./globals.css";
import { Header } from "../components/Header";

export const metadata = {
  title: "CallIQ — Conversation Intelligence",
  description: "AI analysis for MR–Doctor tele-calls",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans">
        <Header />
        <main className="mx-auto max-w-6xl px-5 py-8">{children}</main>
      </body>
    </html>
  );
}
