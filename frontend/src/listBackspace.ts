import { Extension } from "@tiptap/react";

/**
 * Google-Docs-style Backspace in lists: at the very start of a list item, Backspace removes the
 * bullet (lifts the item out one level) instead of ProseMirror's default, which merges the line into
 * the previous item as a second paragraph and leaves it stuck inside the list.
 */
export const ListBackspace = Extension.create({
  name: "listBackspace",
  priority: 1000, // run before the list extensions' own keymaps

  addKeyboardShortcuts() {
    return {
      Backspace: ({ editor }) => {
        const { empty, $from } = editor.state.selection;
        if (!empty || $from.parentOffset !== 0) return false;

        // 1) Start of a list item -> remove the bullet.
        if ($from.depth >= 2) {
          const item = $from.node($from.depth - 1);
          // only in the item's first paragraph (not a later paragraph inside it)
          if (item.type.name === "listItem" && $from.index($from.depth - 1) === 0) {
            return editor.commands.liftListItem("listItem");
          }
        }

        // 2) Start of a plain line right after a list -> join its text onto the last list item,
        //    instead of the default (which turns the line back into a bullet).
        const before = $from.depth >= 1 ? $from.doc.resolve($from.before()).nodeBefore : null;
        if (before && (before.type.name === "bulletList" || before.type.name === "orderedList")) {
          return editor.commands.joinTextblockBackward();
        }
        return false;
      },
    };
  },
});
