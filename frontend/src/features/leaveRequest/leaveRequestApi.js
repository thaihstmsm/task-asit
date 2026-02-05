import { apiClient } from '../../services/api/client'

export const leaveRequestApi = {
    confirmLeave: (requestData) =>
        apiClient.post('/confirm/leave', {
            data: requestData.data,
            additional_requests: []
        })
}
