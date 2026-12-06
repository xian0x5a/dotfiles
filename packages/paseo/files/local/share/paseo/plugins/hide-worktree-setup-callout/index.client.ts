import type { PluginClientContext } from "@getpaseo/plugin/client";
import { autoDismissWorktreeSetupCallouts } from "./client/web";

export default function contribute(_client: PluginClientContext) {
  return autoDismissWorktreeSetupCallouts();
}
