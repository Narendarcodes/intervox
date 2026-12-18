import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Intervox",
  description: "AI voice interviewer",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
