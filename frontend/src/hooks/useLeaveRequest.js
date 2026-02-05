import { useState, useCallback } from 'react'
import { leaveRequestApi } from '../features/leaveRequest/leaveRequestApi'
import { DEFAULT_MESSAGES, MESSAGE_TYPES } from '../constants'

export function useLeaveRequest() {
    const [currentRequest, setCurrentRequest] = useState(null)
    const [currentProgress, setCurrentProgress] = useState(null)
    const [isLoading, setIsLoading] = useState(false)
    const [isActionCompleted, setIsActionCompleted] = useState(false)

    const confirmLeave = useCallback(async (requestData, onSuccess) => {
        if (!requestData || isActionCompleted) return

        setIsLoading(true)
        setIsActionCompleted(true)

        try {
            const data = await leaveRequestApi.confirmLeave(requestData)

            if (onSuccess) {
                onSuccess(data)
            }

            return data
        } catch (error) {
            setIsActionCompleted(false)
            throw error
        } finally {
            setIsLoading(false)
        }
    }, [isActionCompleted])

    const resetRequest = useCallback(() => {
        setCurrentRequest(null)
        setCurrentProgress(null)
        setIsActionCompleted(false)
    }, [])

    return {
        currentRequest,
        setCurrentRequest,
        currentProgress,
        setCurrentProgress,
        isLoading,
        isActionCompleted,
        setIsActionCompleted,
        confirmLeave,
        resetRequest
    }
}
