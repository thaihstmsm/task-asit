import { apiClient } from '../../services/api/client'

export const referenceApi = {
    getLeaveTypes: () =>
        apiClient.get('/reference/leave-types')
}
