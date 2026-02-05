const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

class ApiClient {
    async fetch(endpoint, options = {}) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            })

            if (!response.ok) {
                throw new Error(`API Error: ${response.status}`)
            }

            return await response.json()
        } catch (error) {
            console.error('API Error:', error)
            throw error
        }
    }

    get(endpoint) {
        return this.fetch(endpoint, { method: 'GET' })
    }

    post(endpoint, data) {
        return this.fetch(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        })
    }
}

export const apiClient = new ApiClient()
