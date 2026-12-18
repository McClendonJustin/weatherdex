// Remembers, in this browser, whether a trainer chose "Do not show again" for the getting-started steps
// on the Home page. Each trainer gets their own key, so two accounts on one browser don't affect each other.
// Used by components/OnboardingSteps.jsx (hides them) and pages/Profile.jsx (brings them back).
const keyFor = (user) => `weatherdex_hide_steps_${user.id ?? user.trainer_name}`

export const stepsHidden = (user) => localStorage.getItem(keyFor(user)) === '1'

export const setStepsHidden = (user, hidden) => {
  if (hidden) localStorage.setItem(keyFor(user), '1')
  else localStorage.removeItem(keyFor(user))
}
