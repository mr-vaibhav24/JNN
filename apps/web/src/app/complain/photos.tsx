"use client";

import { useEffect, useRef } from "react";
import { Icon } from "@/components/icon";
import { useText } from "@/lib/browser";

export type Photo = { file: File; url: string };
const MOST = 3;

/** Up to three photos, each with its own remove button. */
export function PhotoPicker({ photos, onChange }: { photos: Photo[]; onChange: (photos: Photo[]) => void }) {
  const { t } = useText();
  const urls = useRef(new Set<string>());

  useEffect(() => {
    const all = urls.current;
    return () => all.forEach((url) => URL.revokeObjectURL(url));
  }, []);

  function add(files: FileList | null) {
    const added = [...(files ?? [])].slice(0, MOST - photos.length).map((file) => ({ file, url: URL.createObjectURL(file) }));
    added.forEach((p) => urls.current.add(p.url));
    onChange([...photos, ...added]);
  }

  return (
    <fieldset className="text-sm">
      <legend className="mb-1.5 font-medium">{t.photos}</legend>
      <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4" aria-label={t.pickedPhotos}>
        {photos.map((p, n) => (
          <li key={p.url} className="rise relative">
            {/* eslint-disable-next-line @next/next/no-img-element -- a photo on this phone, not from a server */}
            <img src={p.url} alt={`${t.pickedPhotos} ${n + 1}`} className="aspect-square w-full rounded-2xl object-cover" />
            <button type="button" aria-label={`${t.removePhoto} ${n + 1}`} className="absolute right-1 top-1 grid size-11 place-items-center" onClick={() => onChange(photos.filter((x) => x !== p))}>
              <span className="grid size-8 place-items-center rounded-full bg-[#380f20]/85 text-white shadow-lift"><Icon name="close" size={16} /></span>
            </button>
          </li>
        ))}
        {photos.length < MOST ? (
          <li>
            <label className="relative flex aspect-square cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-[var(--line-strong)] bg-subdued p-2 text-center text-rose hover:border-rose hover:bg-wall has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand">
              <Icon name="camera" size={28} /><span className="font-medium">{t.addPhoto}</span>
              <input name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple className="absolute inset-0 cursor-pointer opacity-0" onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
            </label>
          </li>
        ) : null}
      </ul>
    </fieldset>
  );
}
