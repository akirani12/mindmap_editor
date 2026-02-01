import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Task Breaker - AI Task Management',
  description: 'Hierarchical task management with AI-powered task breakdown',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className="min-h-screen bg-gray-50">
        <header className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-5xl mx-auto px-4 py-4">
            <h1 className="text-2xl font-bold text-teal-600">
              Task Breaker
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              AI-powered hierarchical task management
            </p>
          </div>
        </header>
        <main className="max-w-5xl mx-auto px-4 py-6">
          {children}
        </main>
      </body>
    </html>
  );
}
