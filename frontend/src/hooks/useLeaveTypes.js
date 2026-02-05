import { useState, useEffect } from 'react'
import { referenceApi } from '../features/reference/referenceApi'

export function useLeaveTypes() {
    const [leaveTypes, setLeaveTypes] = useState([])
    const [isLoading, setIsLoading] = useState(true)
    const [error, setError] = useState(null)

    useEffect(() => {
        const fetchLeaveTypes = async () => {
            try {
                setIsLoading(true)
                const data = await referenceApi.getLeaveTypes()
                setLeaveTypes(data)
            } catch (err) {
                setError(err.message)
                console.error('Error fetching leave types:', err)
            } finally {
                setIsLoading(false)
            }
        }

        fetchLeaveTypes()
    }, [])

    return { leaveTypes, isLoading, error }
}
