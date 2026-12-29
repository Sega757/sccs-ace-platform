/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  output: 'standalone', // minimal runtime bundle for the Docker image
};

module.exports = nextConfig;
