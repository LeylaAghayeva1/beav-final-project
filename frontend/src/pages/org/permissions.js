// What the logged-in member may do in this organization (the backend sends the list of permissions)
export const can = (org, permission) => org.permissions.includes(permission)
