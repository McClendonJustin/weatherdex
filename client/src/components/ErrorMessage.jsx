// A red box for when a page could not load its data.
export default function ErrorMessage({ children = 'Something went wrong. Please try again.' }) {
  return (
    <div role="alert" className="rounded-lg bg-rose-50 p-4 text-sm font-medium text-rose-700 ring-1 ring-rose-200">
      {children}
    </div>
  )
}
