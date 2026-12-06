import { Platform } from "react-native";

// Paseo (0.19) has neither a setting nor a plugin API for sidebar callouts, so this presses
// the callout's own dismiss button. That goes through the app's normal dismissal: it is
// remembered per project, and a lower-priority callout queued behind this one still shows,
// which hiding the callout with CSS would not allow.
//
// The selector relies on testIDs in the Paseo app (react-native-web renders testID as
// data-testid): `worktree-setup-callout-<projectId>` from
// packages/app/src/components/worktree-setup-callout-policy.ts, plus the `-dismiss` suffix
// added by packages/app/src/components/sidebar-callout.tsx.
const WORKTREE_SETUP_DISMISS_BUTTON_SELECTOR =
  '[data-testid^="worktree-setup-callout-"][data-testid$="-dismiss"]';

// The plugin typechecks without the DOM library. Declare only what this module uses.
interface ElementLike {
  click(): void;
  matches(selector: string): boolean;
  querySelectorAll(selector: string): Iterable<ElementLike>;
}
interface MutationRecordLike {
  addedNodes: Iterable<unknown>;
}
declare const document: { body: unknown } & Pick<ElementLike, "querySelectorAll">;
declare class MutationObserver {
  constructor(callback: (records: MutationRecordLike[]) => void);
  observe(target: unknown, options: { childList: boolean; subtree: boolean }): void;
  disconnect(): void;
}

function isElement(node: unknown): node is ElementLike {
  return typeof (node as Partial<ElementLike>).matches === "function";
}

function findDismissButtons(root: ElementLike): ElementLike[] {
  const descendants = [...root.querySelectorAll(WORKTREE_SETUP_DISMISS_BUTTON_SELECTOR)];
  return root.matches(WORKTREE_SETUP_DISMISS_BUTTON_SELECTOR) ? [root, ...descendants] : descendants;
}

export function autoDismissWorktreeSetupCallouts(): () => void {
  if (Platform.OS !== "web") {
    // iOS and Android render no DOM to watch; the callout stays dismissable by hand there.
    return () => {};
  }

  // Inspect only newly added subtrees: agent output streams constant DOM mutations, and
  // rescanning the whole document on each one would be wasted work.
  const observer = new MutationObserver((records) => {
    records
      .flatMap((record) => [...record.addedNodes])
      .filter(isElement)
      .flatMap(findDismissButtons)
      .forEach((button) => button.click());
  });
  observer.observe(document.body, { childList: true, subtree: true });
  // A callout rendered before the plugin loaded is already in the DOM.
  [...document.querySelectorAll(WORKTREE_SETUP_DISMISS_BUTTON_SELECTOR)].forEach((button) =>
    button.click(),
  );
  return () => observer.disconnect();
}
