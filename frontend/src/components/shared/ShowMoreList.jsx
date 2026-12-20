import { useState } from 'react';
import { useI18n } from '@/i18n';
import { Button } from '@/components/ui/Button';

export function ShowMoreList({ items, step = 20, children }) {
  const { t } = useI18n();
  const [limit, setLimit] = useState(step);
  const hidden = items.length - limit;

  return (
    <>
      {items.slice(0, limit).map(children)}
      {hidden > 0 && (
        <Button
          variant="outline"
          className="col-span-full w-full print:hidden"
          onClick={() => setLimit((current) => current + step)}
        >
          {t('table.showMore', { count: hidden })}
        </Button>
      )}
    </>
  );
}
