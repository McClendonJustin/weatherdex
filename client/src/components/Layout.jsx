import { Outlet } from 'react-router'
import Header from './Header'
import Footer from './Footer'

// The frame around every page: header on top, footer at the bottom, and the current page (the
// <Outlet />) in between. App.jsx puts all the routes inside this.
export default function Layout() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased">
      <Header />
      <div className="flex-1">
        <Outlet />
      </div>
      <Footer />
    </div>
  )
}
