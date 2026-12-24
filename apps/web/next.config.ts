import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  transpilePackages: ['@bhuladajyu/shared'],
  reactStrictMode: true,
};

export default nextConfig;
