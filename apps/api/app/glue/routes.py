# Scaffold-owned glue file (KNM-085). Modules register at the markers below; do not edit the marked lines by hand.
# knm:imports
from app.deployments.router import mount as mount_deployments

routes: list[dict[str, object]] = [
    # knm:entries
    {"id": "deployments", "mount": mount_deployments},
    # knm:entries-end
]
