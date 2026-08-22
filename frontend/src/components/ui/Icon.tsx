import type { ReactNode, SVGProps } from 'react';

export type IconName =
  | 'dashboard'
  | 'flows'
  | 'modules'
  | 'upload'
  | 'history'
  | 'evidence'
  | 'validations'
  | 'assistant'
  | 'search'
  | 'arrow'
  | 'check'
  | 'clock';

interface IconProps extends SVGProps<SVGSVGElement> {
  name: IconName;
}

const paths: Record<IconName, ReactNode> = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
    </>
  ),
  flows: (
    <>
      <circle cx="5" cy="6" r="2" />
      <circle cx="19" cy="6" r="2" />
      <circle cx="12" cy="18" r="2" />
      <path d="M7 6h10M6.5 8l4.5 8M17.5 8 13 16" />
    </>
  ),
  modules: (
    <>
      <path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z" />
      <path d="M10 7h4M7 10v4M17 10v4M10 17h4" />
    </>
  ),
  upload: (
    <>
      <path d="M12 16V4M7.5 8.5 12 4l4.5 4.5" />
      <path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4" />
    </>
  ),
  history: (
    <>
      <path d="M4 6v5h5" />
      <path d="M5.5 16.5A8 8 0 1 0 4 11" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  evidence: (
    <>
      <path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6Z" />
      <circle cx="12" cy="12" r="2.5" />
    </>
  ),
  validations: (
    <>
      <path d="M5 12.5 9.5 17 19 7.5" />
      <path d="M20 12a8 8 0 1 1-4.5-7.2" />
    </>
  ),
  assistant: (
    <>
      <rect x="4" y="6" width="16" height="13" rx="3" />
      <path d="M9 11h.01M15 11h.01M9 15h6M12 3v3" />
      <circle cx="12" cy="3" r="1" />
    </>
  ),
  search: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-4-4" />
    </>
  ),
  arrow: <path d="M5 12h14M14 7l5 5-5 5" />,
  check: <path d="m5 12 4 4L19 6" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
};

export function Icon({ name, className = 'h-5 w-5', ...props }: IconProps) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...props}
    >
      {paths[name]}
    </svg>
  );
}
