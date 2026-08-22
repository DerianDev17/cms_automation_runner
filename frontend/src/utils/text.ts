const SPANISH_TERMS: Record<string, string> = {
  accounts: 'cuentas',
  activacion: 'activación',
  automatizacion: 'automatización',
  cards: 'tarjetas',
  catalogo: 'catálogo',
  codigo: 'código',
  clients: 'clientes',
  emision: 'emisión',
  ejecucion: 'ejecución',
  modulo: 'módulo',
  modulos: 'módulos',
  none: 'general',
  opcion: 'opción',
  parametros: 'parámetros',
  params: 'parámetros',
  reposicion: 'reposición',
  renovacion: 'renovación',
  suspension: 'suspensión',
};

export function humanizeLabel(value: string): string {
  return value
    .replaceAll('_', ' ')
    .replace(/\p{L}+/gu, (word) => {
      const replacement = SPANISH_TERMS[word.toLocaleLowerCase('es')];
      if (!replacement) return word;
      if (word === word.toLocaleUpperCase('es')) return replacement.toLocaleUpperCase('es');
      if (word[0] === word[0].toLocaleUpperCase('es')) {
        return replacement[0].toLocaleUpperCase('es') + replacement.slice(1);
      }
      return replacement;
    });
}
