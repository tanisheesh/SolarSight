"use client";

import { Archive, Printer } from "lucide-react";
import { useState } from "react";
import { FilterNote } from "@/components/features/workspace/filter-bar";
import { Report, SECTIONS, type SectionName } from "@/components/features/workspace/report";
import type { ViewProps } from "@/components/features/workspace/views";
import { Block, ViewIntro } from "@/components/ui/block";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { SaveButton } from "@/components/ui/save-button";
import { Slider } from "@/components/ui/slider";
import { filesOf, save, zipOf } from "@/lib/files";

export function ReportView(props: ViewProps) {
  const { analysis, roofs, shown, assumptions } = props;
  const [name, setName] = useState(props.title);
  const [rows, setRows] = useState(20);
  const [sections, setSections] = useState<readonly SectionName[]>(
    Object.keys(SECTIONS) as SectionName[],
  );
  const files = filesOf(analysis, roofs, assumptions);

  function toggle(section: SectionName) {
    setSections((chosen) =>
      chosen.includes(section) ? chosen.filter((other) => other !== section) : [...chosen, section],
    );
  }

  return (
    <div>
      <div className="print:hidden">
        <ViewIntro title="Report">
          Download every part of the analysis on its own, or all of it at once. The report below can
          be printed or saved as a PDF.
        </ViewIntro>
        <Block
          title="Files"
          action={
            <Button onClick={() => save(zipOf(files))}>
              <Archive aria-hidden="true" size={17} />
              All files as ZIP
            </Button>
          }
        >
          <ul className="grid gap-x-12 border-t border-line sm:grid-cols-2">
            {files.map((file) => (
              <li
                key={file.name}
                className="flex items-center justify-between gap-4 border-b border-line py-1.5"
              >
                <span className="min-w-0">
                  <span className="font-medium">{file.name}</span>
                  <span className="block text-sm text-quiet">{file.about}</span>
                </span>
                <SaveButton file={file} />
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-quiet">
            The files hold all roofs with your assumptions. “Roofs” saves the filtered list, and
            “Map” saves the picture of the map.
          </p>
        </Block>
        <div className="mt-12">
          <Block
            title="Printed report"
            action={
              <Button variant="secondary" onClick={() => window.print()}>
                <Printer aria-hidden="true" size={17} />
                Print or save as PDF
              </Button>
            }
          >
            <div className="grid items-start gap-6 lg:grid-cols-3">
              <Field
                label="Title"
                value={name}
                maxLength={120}
                onChange={(event) => setName(event.target.value)}
              />
              <Slider
                label="Roofs in the list"
                value={rows}
                min={5}
                max={100}
                step={5}
                show={String}
                onChange={setRows}
              />
              <fieldset>
                <legend className="text-sm text-quiet">Parts</legend>
                <div className="flex flex-wrap gap-x-5">
                  {(Object.entries(SECTIONS) as [SectionName, string][]).map(([key, label]) => (
                    <label
                      key={key}
                      className="flex min-h-11 cursor-pointer items-center gap-2 text-[15px]"
                    >
                      <input
                        type="checkbox"
                        checked={sections.includes(key)}
                        onChange={() => toggle(key)}
                        className="size-4 accent-accent"
                      />
                      {label}
                    </label>
                  ))}
                </div>
              </fieldset>
            </div>
            <FilterNote {...props} />
          </Block>
        </div>
      </div>
      {shown.length ? (
        <Report {...props} title={name} rows={rows} sections={sections} />
      ) : (
        <p className="mt-8 text-quiet">No roof passes this filter.</p>
      )}
    </div>
  );
}
