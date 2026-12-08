export async function api(path, options) {
    const response = await fetch(path, options)
    const data = await response.json().catch(() => null)
    if (response.status === 413) {
        throw new Error(data?.error || (path === '/api/cv/parse' ? 'CV tối đa 5 MB.' : 'Dữ liệu gửi lên vượt giới hạn cho phép.'))
    }
    if (!response.ok || !data) {
        throw new Error(data?.error || 'Không kết nối được API. Kiểm tra Flask đang chạy ở cổng 5000.')
    }
    return data
}

