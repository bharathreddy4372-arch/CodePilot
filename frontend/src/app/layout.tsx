import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'CodePilot AI - Autonomous AI Software Engineer Platform',
  description: 'Understand tasks, write code, execute in sandbox, debug errors, and iteratively improve until completed.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-darkBg text-slate-100 min-h-screen font-sans antialiased selection:bg-neonCyan selection:text-slate-950">
        {children}
      </body>
    </html>
  );
}
