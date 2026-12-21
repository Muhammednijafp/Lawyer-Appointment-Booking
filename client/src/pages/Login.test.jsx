import { MemoryRouter } from 'react-router-dom'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { AuthContext } from '../context/authContextInstance'
import Login from './Login'

describe('Login page one-time post-registration autofill & attributes', () => {
  it('autofills username and password once after registration and sets password manager autocomplete', () => {
    const loginUser = vi.fn()

    render(
      <AuthContext.Provider value={{ user: null, loginUser }}>
        <MemoryRouter
          initialEntries={[
            {
              pathname: '/login',
              state: {
                prefillUsername: 'adv_meera',
                prefillPassword: 'SecretPassword123',
                justRegistered: true,
                registeredRole: 'LAWYER',
              },
            },
          ]}
        >
          <Login />
        </MemoryRouter>
      </AuthContext.Provider>
    )

    const usernameInput = screen.getByLabelText(/Username/i)
    const passwordInput = screen.getByLabelText(/^Password$/i)

    expect(usernameInput).toHaveValue('adv_meera')
    expect(passwordInput).toHaveValue('SecretPassword123')
    expect(usernameInput).toHaveAttribute('autocomplete', 'username')
    expect(passwordInput).toHaveAttribute('autocomplete', 'current-password')
    expect(screen.getByText(/Registration complete!/i)).toBeInTheDocument()
  })
})
