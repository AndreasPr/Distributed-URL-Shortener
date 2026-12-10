if (process.env.VERCEL_ENV === 'production' && process.env.NEXT_PUBLIC_LOCAL_AUTH === 'true') throw new Error('LocalAuth must not be deployed publicly')
/** @type {import('next').NextConfig} */
module.exports = { reactStrictMode: true,
  async rewrites() { return [{source:'/s/:code',destination:'/api/short/:code'}]; },
  async headers() { return [{source:'/bio/:path*', headers:[
    {key:'X-Robots-Tag',value:'noindex, nofollow, noarchive'},
    {key:'Cache-Control',value:'no-store'},
  ]}]; }
}
