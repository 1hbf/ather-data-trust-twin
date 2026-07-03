import type { Metadata } from 'next';
import './styles.css';

export const metadata: Metadata = {
  title: 'Ather Data Trust Twin',
  description: 'Data governance, lineage, and AI readiness MVP',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
