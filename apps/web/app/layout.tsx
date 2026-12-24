import type { Metadata } from 'next';
import { Noto_Sans_Devanagari, PT_Mono, Playfair_Display } from 'next/font/google';
import './globals.css';

const playfair = Playfair_Display({
  subsets: ['latin'],
  weight: ['700'],
  variable: '--font-display',
});

const notoDevanagari = Noto_Sans_Devanagari({
  subsets: ['devanagari', 'latin'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-ui',
});

const ptMono = PT_Mono({
  subsets: ['latin'],
  weight: ['400'],
  variable: '--font-mono',
});

export const metadata: Metadata = {
  title: 'BHULADAJYU RIDE',
  description: 'Rooted in Kumaon',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="hi"
      className={`${playfair.variable} ${notoDevanagari.variable} ${ptMono.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
