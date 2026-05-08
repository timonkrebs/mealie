from uuid import uuid4

import pytest

from tests.utils import api_routes

DYNAMIC_FIELDS = {
    "id",
    "createdAt",
    "updatedAt",
    "created_at",
    "updated_at",
    "groupId",
    "householdId",
    "userId",
    "shoppingListId",
}


def _strip_dynamic(obj):
    if isinstance(obj, dict):
        return {k: _strip_dynamic(v) for k, v in obj.items() if k not in DYNAMIC_FIELDS}
    if isinstance(obj, list):
        return [_strip_dynamic(v) for v in obj]
    return obj


@pytest.mark.parametrize(
    "method,path,payload,expected_status",
    [
        pytest.param(
            "post",
            api_routes.households_shopping_items,
            {"shopping_list_id": "PLACEHOLDER", "note": "test item", "quantity": 1},
            201,
            id="create-item",
        ),
        pytest.param(
            "put",
            "PLACEHOLDER",
            {"shopping_list_id": "PLACEHOLDER", "checked": True},
            200,
            id="update-item",
        ),
        pytest.param(
            "get",
            "PLACEHOLDER",
            None,
            404,
            id="item-not-found",
        ),
    ],
)
def test_shopping_list_items(api_client, unique_user, shopping_list, snapshot, method, path, payload, expected_status):
    if method == "post":
        payload["shopping_list_id"] = str(shopping_list.id)
        resp = api_client.post(path, json=payload, headers=unique_user.token)
    elif method == "put":
        item = create_item(api_client, unique_user, shopping_list)
        payload["shopping_list_id"] = str(shopping_list.id)
        resp = api_client.put(
            f"{api_routes.households_shopping_items}/{item['id']}", json=payload, headers=unique_user.token
        )
    elif method == "get":
        resp = api_client.get(f"{api_routes.households_shopping_items}/{uuid4()}", headers=unique_user.token)

    assert resp.status_code == expected_status
    data = _strip_dynamic(resp.json())
    assert data == snapshot


def create_item(api_client, unique_user, shopping_list):
    payload = {"shopping_list_id": str(shopping_list.id), "note": "snapshot test item", "quantity": 1}
    resp = api_client.post(api_routes.households_shopping_items, json=payload, headers=unique_user.token)
    assert resp.status_code == 201
    data = resp.json()
    return data["createdItems"][0]
