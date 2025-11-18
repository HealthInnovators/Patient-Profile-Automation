import '../styles/globals.css';
import type { ReactNode } from 'react';

export const metadata = {
  title: 'Patient Profile Automation',
  description: 'Upload medical documents and auto-populate profiles'
};

export const viewport = {
  width: 'device-width',
  initialScale: 1
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <main>{children}</main>
      </body>
    </html>
  );
}
