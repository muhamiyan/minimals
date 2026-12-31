<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { ScrollArea, TextInput } from 'frappe-ui'
import {
  List,
  ListCell,
  ListHeader,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import FieldLabel from '@/shared/components/FieldLabel.vue'

export interface VariableRow {
  name: string
  value: string
}

const props = defineProps<{
  rows: VariableRow[]
}>()

const { t } = useI18n()

const columns = {
  base: ['2rem', 'minmax(9rem,1fr)', 'minmax(9rem,1fr)'],
}
</script>

<template>
  <div class="max-w-full overflow-hidden rounded-6 border border-outline-gray-1">
    <ScrollArea orientation="both" class="w-full" viewport-class="pb-1">
    <div class="min-w-fit">
    <List
      :row-height="48"
      :columns="columns"
      divider="full"
      class="text-base text-ink-gray-7 list-gap-2 list-row-px-0"
      :style="{ minWidth: '24rem' }"
    >
      <ListHeader class="!h-auto min-h-8 py-1">
        <ListHeaderCell class="justify-center">#</ListHeaderCell>
        <ListHeaderCell class="px-3">{{ t('transactions.form.variableName') }}</ListHeaderCell>
        <ListHeaderCell class="px-3">
          <FieldLabel :label="t('transactions.form.variableValue')" required />
        </ListHeaderCell>
      </ListHeader>
      <ListRows :items="props.rows" v-slot="{ item, index }">
        <ListRow :value="item.name" class="min-h-12 w-full">
          <ListCell class="justify-center tabular-nums text-ink-gray-4">
            {{ index + 1 }}
          </ListCell>
          <ListCell class="min-w-0 self-center px-1">
            <div class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5">
              <code class="truncate">{{ item.name }}</code>
            </div>
          </ListCell>
          <ListCell class="min-w-0 self-center px-1">
            <TextInput
              v-model="item.value"
              type="number"
              placeholder="0"
              required
              class="w-full"
              variant="ghost"
              size="md"
              :aria-label="item.name"
            />
          </ListCell>
        </ListRow>
      </ListRows>
    </List>
    </div>
    </ScrollArea>
  </div>
</template>
