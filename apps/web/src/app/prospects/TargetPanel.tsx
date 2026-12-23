"use client";

import { useRef } from "react";
import {
  BriefcaseBusiness,
  Globe2,
  Landmark,
  Pencil,
  Target as Aim,
  UserRound,
  X,
} from "lucide-react";
import type { Target } from "@/lib/api";
import { saveTarget } from "./actions";
import { Submit } from "./Submit";

export default function TargetPanel({
  target,
  requestKey,
}: {
  target: Target;
  requestKey: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const fields = [
    {
      label: "Region",
      name: "regions",
      value: target.regions.join(", "),
      icon: Globe2,
      example: "United Kingdom",
    },
    {
      label: "Industry",
      name: "industries",
      value: target.industries.join(", "),
      icon: Landmark,
      example: "Retail",
    },
    {
      label: "Service",
      name: "service",
      value: target.service,
      icon: BriefcaseBusiness,
      example: "E-commerce testing",
    },
    {
      label: "Buyer role",
      name: "buyer_role",
      value: target.buyer_role,
      icon: UserRound,
      example: "Head of QA",
    },
  ];
  return (
    <aside className="card target" id="target">
      <h2>
        <Aim size={20} />
        Target profile
      </h2>
      <p>Define who you want to reach and what you can offer.</p>
      <dl>
        {fields.map(({ label, value, icon: Icon }) => (
          <div key={label}>
            <dt>
              <Icon size={16} />
              {label}
            </dt>
            <dd>{value || <span>Not set</span>}</dd>
          </div>
        ))}
      </dl>
      <button className="secondary" onClick={() => dialog.current?.showModal()}>
        <Pencil size={15} />
        {target.version ? "Edit" : "Set"} target profile
      </button>
      <dialog ref={dialog} aria-labelledby="edit-title">
        <div className="between">
          <h2 id="edit-title">Target profile</h2>
          <button
            className="icon"
            aria-label="Close"
            onClick={() => dialog.current?.close()}
          >
            <X size={18} />
          </button>
        </div>
        <p>These preferences guide reviews. They don’t count as evidence.</p>
        <form action={saveTarget.bind(null, target.version, requestKey)}>
          {fields.map(({ label, name, value, example }) => (
            <label key={name}>
              {label}
              <input
                name={name}
                defaultValue={value ?? ""}
                placeholder={example}
                maxLength={100}
              />
            </label>
          ))}
          <details>
            <summary>Optional filters</summary>
            <p>Separate multiple entries with commas.</p>
            <label>
              Use cases
              <input
                name="use_cases"
                defaultValue={target.use_cases.join(", ")}
              />
            </label>
            <label>
              Required domains
              <input
                name="required_domains"
                defaultValue={target.required_domains.join(", ")}
              />
            </label>
            <label>
              Required technologies
              <input
                name="required_technologies"
                defaultValue={target.required_technologies.join(", ")}
              />
            </label>
          </details>
          <Submit>Save target</Submit>
        </form>
      </dialog>
    </aside>
  );
}
