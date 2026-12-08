# Scaffold-owned glue file (KNM-085). Modules register at the markers below; do not edit the marked lines by hand.
# knm:imports
from app.deployments.router import mount as mount_deployments
from app.documents.router import mount as mount_documents

routes: list[dict[str, object]] = [
    # knm:entries
    {"id": "deployments", "mount": mount_deployments},
    {"id": "documents", "mount": mount_documents},
    # knm:entries-end
]
