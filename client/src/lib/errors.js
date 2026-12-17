// Turns an axios error from Django REST Framework into something a form can show.
// DRF sends field problems as { field: ["message", ...] } (a 400) and other problems as { detail: "message" }.
export function parseApiError(error) {
  const data = error.response?.data

  // No response at all means the server could not be reached.
  if (!error.response) {
    return { fields: {}, message: 'Could not reach the server. Please try again.' }
  }

  if (data && typeof data === 'object' && !Array.isArray(data)) {
    const { detail, non_field_errors: nonField, ...rest } = data
    const fields = {}
    for (const [name, value] of Object.entries(rest)) {
      fields[name] = Array.isArray(value) ? value.join(' ') : String(value)
    }
    const message =
      detail || (Array.isArray(nonField) ? nonField.join(' ') : '') ||
      (Object.keys(fields).length ? '' : 'Something went wrong. Please try again.')
    return { fields, message }
  }

  return { fields: {}, message: 'Something went wrong. Please try again.' }
}
