#!/usr/bin/env python3
from typing import Iterable, Optional

from .client import JdUnionClient, JSONObject


def category_goods_get(client: JdUnionClient, parent_id: int = 0) -> JSONObject:
    return client.call(
        method="jd.union.open.category.goods.get",
        biz_params={"parentId": parent_id},
        require_auth=False,
    )


def goods_jingfen_query(
    client: JdUnionClient,
    elite_id: int,
    page_index: int = 1,
    page_size: int = 50,
    sort_name: Optional[str] = None,
    fields: Optional[Iterable[str]] = None,
) -> JSONObject:
    goods_req: JSONObject = {
        "eliteId": elite_id,
        "pageIndex": page_index,
        "pageSize": page_size,
    }
    if sort_name:
        goods_req["sortName"] = sort_name
    if fields:
        goods_req["fields"] = ",".join(fields)

    req: JSONObject = {"goodsReq": goods_req}

    return client.call(
        method="jd.union.open.goods.jingfen.query",
        biz_params=req,
        require_auth=False,
    )


def goods_query(
    client: JdUnionClient,
    keyword: Optional[str] = None,
    sku_ids: Optional[Iterable[int]] = None,
    page_index: int = 1,
    page_size: int = 20,
    has_best_coupon: bool = False,
    fields: Optional[Iterable[str]] = None,
) -> JSONObject:
    goods_req_dto: JSONObject = {
        "pageIndex": page_index,
        "pageSize": page_size,
    }
    if keyword:
        goods_req_dto["keyword"] = keyword
    if sku_ids:
        goods_req_dto["skuIds"] = list(sku_ids)
    if has_best_coupon:
        goods_req_dto["hasBestCoupon"] = 1
    if fields:
        goods_req_dto["fields"] = ",".join(fields)

    req: JSONObject = {"goodsReqDTO": goods_req_dto}

    return client.call(
        method="jd.union.open.goods.query",
        biz_params=req,
        require_auth=True,
    )
