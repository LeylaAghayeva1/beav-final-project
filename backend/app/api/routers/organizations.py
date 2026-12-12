"""HTTP routes: organization workspaces, members and invitation links (FR-15)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.organization import InviteCreate, OrgCreate, OrgUpdate, RoleChange
from ...services import invitation_service, organization_service
from .. import serializers as S
from ..deps import current_user, verified_user

router = APIRouter(tags=["organizations"])


@router.get("/organizations")
def my_organizations(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success([S.org_with_role(m) for m in organization_service.my_memberships(db, user)])


@router.post("/organizations", status_code=201)
def create_organization(body: OrgCreate, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    m = organization_service.create(db, user, body.name, body.description)
    return success(S.org_with_role(m), "Organization created.", status_code=201)


@router.get("/organizations/{org_id}")
def get_organization(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.org_with_role(organization_service.get(db, user, org_id)))


@router.put("/organizations/{org_id}")
def update_organization(org_id: int, body: OrgUpdate, user: User = Depends(verified_user),
                        db: Session = Depends(get_db)):
    m = organization_service.update(db, user, org_id, body.model_dump(exclude_none=True))
    return success(S.org_with_role(m), "Organization updated.")


@router.delete("/organizations/{org_id}")
def delete_organization(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    organization_service.delete(db, user, org_id)
    return success(None, "Organization deleted.")


# ---------------------------------------------------------------- members

@router.get("/organizations/{org_id}/members")
def list_members(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success([S.member(m) for m in organization_service.members(db, user, org_id)])


@router.patch("/organizations/{org_id}/members/{membership_id}")
def change_role(org_id: int, membership_id: int, body: RoleChange, user: User = Depends(verified_user),
                db: Session = Depends(get_db)):
    m = organization_service.change_role(db, user, org_id, membership_id, body.role)
    return success({"membership_id": m.id, "role": m.role}, "Role updated.")


@router.delete("/organizations/{org_id}/members/{membership_id}")
def remove_member(org_id: int, membership_id: int, user: User = Depends(verified_user),
                  db: Session = Depends(get_db)):
    left = organization_service.remove_member(db, user, org_id, membership_id)
    return success(None, "You left the organization." if left else "Member removed.")


# ---------------------------------------------------------------- invitations

@router.get("/organizations/{org_id}/invitations")
def list_invitations(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success([S.invitation(i) for i in invitation_service.list_for_org(db, user, org_id)])


@router.post("/organizations/{org_id}/invitations", status_code=201)
def create_invitation(org_id: int, body: InviteCreate, user: User = Depends(verified_user),
                      db: Session = Depends(get_db)):
    inv = invitation_service.create(db, user, org_id, body.role)
    return success(S.invitation(inv), "Invitation link created. Share it with the person you want to invite.",
                   status_code=201)


@router.delete("/organizations/{org_id}/invitations/{invitation_id}")
def revoke_invitation(org_id: int, invitation_id: int, user: User = Depends(verified_user),
                      db: Session = Depends(get_db)):
    return success(S.invitation(invitation_service.revoke(db, user, org_id, invitation_id)), "Invitation revoked.")


@router.get("/invitations/{token}")
def view_invitation(token: str, db: Session = Depends(get_db)):
    """Public: shows which organization and role the link is for (no private data)."""
    return success(S.public_invitation(invitation_service.get_valid(db, token)))


@router.post("/invitations/{token}/accept")
def accept_invitation(token: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    org = invitation_service.accept(db, token, user)
    return success({"org_id": org.id, "name": org.name}, f"Welcome to {org.name}!")


@router.post("/invitations/{token}/decline")
def decline_invitation(token: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    invitation_service.decline(db, token, user)
    return success(None, "Invitation declined.")
