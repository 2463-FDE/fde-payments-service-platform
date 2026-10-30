import {
  CheckCircle,
  ClockCounterClockwise,
  WarningCircle,
  XCircle,
} from "@phosphor-icons/react";
import { stateLabel } from "../format";

interface Props {
  state: string;
}

export function StateMark({ state }: Props) {
  const normalized = state.toLowerCase();
  const kind = normalized.includes("exception") || normalized.includes("dead")
    ? "danger"
    : normalized.includes("retry") || normalized.includes("pending") || normalized.includes("accepted")
      ? "warning"
      : normalized.includes("settled") || normalized.includes("matched") || normalized.includes("processed") || normalized.includes("resolved")
        ? "success"
        : "neutral";
  const Icon = kind === "danger"
    ? XCircle
    : kind === "warning"
      ? ClockCounterClockwise
      : kind === "success"
        ? CheckCircle
        : WarningCircle;
  return (
    <span className={`state-mark state-mark--${kind}`}>
      <Icon aria-hidden="true" weight="bold" />
      <span>{stateLabel(state)}</span>
    </span>
  );
}
