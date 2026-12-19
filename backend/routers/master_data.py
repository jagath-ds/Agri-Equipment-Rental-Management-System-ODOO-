from fastapi import APIRouter, Depends

from core.deps import get_current_user
from core.rbac import allow_all
from database import get_db
from schemas.master_data import (
    MachineCreate,
    MachineOut,
    MachineTypeCreate,
    MachineTypeOut,
    MachineTypeUpdate,
    MachineUpdate,
    VillageCreate,
    VillageOut,
    VillageUpdate,
)
from services import master_data as master_data_service

router = APIRouter(prefix="/api", tags=["master data"])

can_set_up = allow_all("machines", "create")
can_remove = allow_all("machines", "delete")


@router.get("/villages", response_model=list[VillageOut])
def list_villages(conn=Depends(get_db), user=Depends(get_current_user)):
    return master_data_service.list_villages(conn)


@router.post("/villages", response_model=VillageOut, status_code=201)
def create_village(data: VillageCreate, conn=Depends(get_db), access=Depends(can_set_up)):
    return master_data_service.create(conn, access.user, "villages", data.model_dump())


@router.patch("/villages/{village_id}", response_model=VillageOut)
def update_village(
    village_id: int, data: VillageUpdate, conn=Depends(get_db), access=Depends(can_set_up)
):
    values = data.model_dump(exclude_unset=True)
    return master_data_service.update(conn, access.user, "villages", village_id, values)


@router.delete("/villages/{village_id}", status_code=204)
def delete_village(village_id: int, conn=Depends(get_db), access=Depends(can_remove)):
    master_data_service.delete(conn, access.user, "villages", village_id)


@router.get("/machine-types", response_model=list[MachineTypeOut])
def list_machine_types(conn=Depends(get_db), user=Depends(get_current_user)):
    return master_data_service.list_machine_types(conn)


@router.post("/machine-types", response_model=MachineTypeOut, status_code=201)
def create_machine_type(data: MachineTypeCreate, conn=Depends(get_db), access=Depends(can_set_up)):
    return master_data_service.create(conn, access.user, "machine_types", data.model_dump())


@router.patch("/machine-types/{type_id}", response_model=MachineTypeOut)
def update_machine_type(
    type_id: int, data: MachineTypeUpdate, conn=Depends(get_db), access=Depends(can_set_up)
):
    values = data.model_dump(exclude_unset=True)
    return master_data_service.update(conn, access.user, "machine_types", type_id, values)


@router.delete("/machine-types/{type_id}", status_code=204)
def delete_machine_type(type_id: int, conn=Depends(get_db), access=Depends(can_remove)):
    master_data_service.delete(conn, access.user, "machine_types", type_id)


@router.get("/machines", response_model=list[MachineOut])
def list_machines(conn=Depends(get_db), access=Depends(allow_all("machines", "read"))):
    return master_data_service.list_machines(conn)


@router.post("/machines", response_model=MachineOut, status_code=201)
def create_machine(data: MachineCreate, conn=Depends(get_db), access=Depends(can_set_up)):
    return master_data_service.create_machine(conn, access.user, data.model_dump())


@router.patch("/machines/{machine_id}", response_model=MachineOut)
def update_machine(
    machine_id: int,
    data: MachineUpdate,
    conn=Depends(get_db),
    access=Depends(allow_all("machines", "update")),
):
    values = data.model_dump(exclude_unset=True)
    return master_data_service.update_machine(conn, access.user, machine_id, values)


@router.delete("/machines/{machine_id}", status_code=204)
def delete_machine(machine_id: int, conn=Depends(get_db), access=Depends(can_remove)):
    master_data_service.delete(conn, access.user, "machines", machine_id)
