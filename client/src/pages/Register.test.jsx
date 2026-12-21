import { MemoryRouter } from 'react-router-dom'
import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { AuthContext } from '../context/authContextInstance'
import Register from './Register'

describe('Register page Bar Council ID enforcement', () => {
  it('shows mandatory Bar Council Enrollment ID field only when Lawyer role is selected', () => {
    render(
      <AuthContext.Provider value={{ user: null }}>
        <MemoryRouter>
          <Register />
        </MemoryRouter>
      </AuthContext.Provider>
    )

    expect(screen.queryByPlaceholderText(/K\/1234\/2020/i)).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Advocate \/ Lawyer/i }))
    const barInput = screen.getByPlaceholderText(/K\/1234\/2020/i)
    expect(barInput).toBeInTheDocument()
    expect(barInput).toBeRequired()
  })
})
