// Ambient module declarations for CSS side-effect imports.
// Required because tsc --noEmit does not know about Next.js built-in CSS loader.
declare module '*.css';
declare module '*.scss';
declare module '*.sass';


// Ambient process declaration (Next.js polyfills it in webpack but tsc --noEmit doesn't know)
declare const process: {
  env: {
    NEXT_PUBLIC_API_URL?: string;
    NODE_ENV?: 'development' | 'production' | 'test';
    [key: string]: string | undefined;
  };
};
