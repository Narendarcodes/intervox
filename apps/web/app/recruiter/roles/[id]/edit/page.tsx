"use client";

import { use } from "react";

import { RoleEditor } from "../../role-editor";

export default function EditRole({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <RoleEditor roleId={id} />;
}
