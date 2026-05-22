/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  images: { domains: ['avatars.githubusercontent.com', 'i.imgur.com'] },
  experimental: { serverActions: { allowedOrigins: ['localhost:3000'] } },
}
module.exports = nextConfig
